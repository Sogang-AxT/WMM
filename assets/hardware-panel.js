(() => {
  const css = document.createElement('style');
  css.textContent = `body{margin:0;background:#18181b;color:#f4f4f5;font:14px/1.5 system-ui,sans-serif}#hw-panel{padding:16px}#hw-panel h2{font-size:17px;margin:0 0 4px}#hw-panel p{margin:5px 0;color:#a1a1aa;font-size:12px}#hw-panel .hw-card{padding:10px 0;border-top:1px solid #3f3f46}#hw-panel .hw-row{display:flex;justify-content:space-between;gap:8px;align-items:center}#hw-panel .hw-log{font:12px/1.5 ui-monospace,monospace;color:#ddd;overflow-wrap:anywhere}#hw-panel .hw-error{color:#fda4af;overflow-wrap:anywhere}#hw-panel select{width:100%;background:#27272a;color:#fff;border:1px solid #52525b;padding:6px;border-radius:6px;margin:3px 0 8px}#hw-panel button:disabled{opacity:.45;cursor:default}#hw-panel button{background:#27272a;color:#fff;border:1px solid #52525b;border-radius:6px;padding:4px 8px;cursor:pointer}`;
  document.head.append(css);
  const panel = document.createElement('main'); panel.id='hw-panel';
  panel.innerHTML='<div class="hw-row"><h2>ESP32 연결 상태</h2></div><p id="hw-mode">연결 상태 확인 중…</p><div class="hw-row"><button id="hw-auto">자동 연결</button><button id="hw-scan">포트 새로고침</button><button id="hw-disconnect">연결 해제</button></div><p id="hw-message" aria-live="polite"></p><div id="hw-selects"></div><button id="hw-connect">선택한 포트 연결</button><div id="hw-boards"></div><p>인트로에서만 연결을 변경할 수 있습니다. 자동 연결은 USB 시리얼 포트에 WHO를 보내 보드 역할을 확인합니다. 포트 열기 시 보드가 재부팅될 수 있습니다.</p><p>최근 수신 신호는 현재 게임 단계와 무관하게 표시됩니다.</p>';
  document.body.append(panel);
  const mode=panel.querySelector('#hw-mode'), boards=panel.querySelector('#hw-boards');
  const colors={connected:'#86efac',unconfigured:'#a1a1aa',error:'#fda4af',unresponsive:'#fcd34d'};
  const labels={connected:'● 연결됨',unconfigured:'○ 미설정',error:'● 연결 실패',unresponsive:'● 응답 없음'};
  const names={P1:'P1 · 숫자 버튼 / 피에조',P2:'P2 · 숫자 버튼 / 피에조',FX:'FX · LED / 서보'};
  const message=panel.querySelector('#hw-message');
  const selects=panel.querySelector('#hw-selects');
  const roleIds=['P1','P2','FX'];
  const inputs={};
  for(const role of roleIds){
    const label=document.createElement('label'); label.textContent=role;
    const sel=document.createElement('select'); sel.setAttribute('aria-label',role+' 시리얼 포트');
    sel.add(new Option('미연결','')); inputs[role]=sel;label.append(sel);selects.append(label);
  }
  const tests=document.createElement('section');
  tests.className='hw-card';
  tests.innerHTML=`
    <h2>개별 테스트</h2>
    <p>인트로에서만 FX 조작 가능 · 서보 작동 시 캡슐이 나올 수 있습니다.</p>
    <div id="motor"></div>
    <p>LED · 선택한 스트립만 3초간 점등</p>
    <div id="strips"></div>
    <label>LED 번호 <input id="pixel" type="number" min="1" max="150" value="1" required></label>
    <span id="pixels"></span>
    <p>가상 숫자 입력 · 인트로에서는 게임 시작, 생년월일 화면에서는 실제 입력으로 반영됩니다.</p>
    <div id="keys"></div>
    <p>버튼 조회 시 최근 RX의 KEYS 뒤에 눌린 번호가 표시됩니다.</p>
    <div id="feedback" role="status"></div>`;
  boards.before(tests);
  css.textContent+=`
    #hw-panel #pixel{width:54px;background:#27272a;color:white;padding:5px;border:1px solid #52525b;border-radius:5px}
    #hw-panel section button{margin:2px;padding:5px 8px}
    #hw-panel section button:enabled:hover{background:#444451}
    #hw-panel #motor button{color:#fcd34d}
    #hw-panel #feedback{color:#93c5fd;min-height:21px}
    #hw-panel .digits{display:grid;grid-template-columns:repeat(10,1fr)}
    #hw-panel .digits button{padding:6px 0}`;
  const feedback=tests.querySelector('#feedback');
  const pixel=tests.querySelector('#pixel');
  let working=false, allowed=false, scene='', connected=new Set(), motorUntil=0;
  function disable(){
    for(const b of panel.querySelectorAll('button, select, input')){
      const {role,action}=b.dataset;
      const available=action==='key' ? ['intro','birthdays'].includes(scene)
        : action==='keys' ? connected.has(role)
        : allowed && (!role || connected.has(role));
      b.disabled=working || !available || (action==='servo' && Date.now()<motorUntil);
    }
  }
  function addTest(container,label,role,action,value=null){
    const button=document.createElement('button');
    button.textContent=label;
    Object.assign(button.dataset,{role,action});
    button.onclick=async()=>{
      if(value===pixel && !pixel.reportValidity()) return;
      working=true;
      disable();
      try{
        feedback.textContent=await window.wmmTest(role,action,value===pixel ? pixel.valueAsNumber : value);
        if(action==='servo'){
          motorUntil=Date.now()+1100;
          setTimeout(disable,1100);
        }
      }catch(e){feedback.textContent=e.message;}
      finally{working=false;disable();}
    };
    container.append(button);
  }
  for(const pin of [27,14]){
    addTest(tests.querySelector('#motor'),'GPIO '+pin+' · 1회 작동','FX','servo',pin);
  }
  for(const strip of ['A','B']){
    addTest(tests.querySelector('#strips'),strip+' 전체 · '+(strip==='A'?25:26)+'번 핀','FX',strip,0);
    addTest(tests.querySelector('#pixels'),strip+' 한 칸','FX',strip,pixel);
  }
  addTest(tests.querySelector('#strips'),'모두 끄기','FX','off');
  for(const role of ['P1','P2']){
    const row=document.createElement('div');
    row.textContent=role+' ';
    addTest(row,'실제 버튼 조회',role,'keys');
    const digits=document.createElement('div');
    digits.className='digits';
    for(let i=0;i<10;i++) addTest(digits,String(i),role,'key',i);
    tests.querySelector('#keys').append(row,digits);
  }
  disable();
  async function scan(){
    const data=await window.wmmPorts();
    for(const role of roleIds){const sel=inputs[role],prev=sel.value;sel.replaceChildren(new Option('미연결',''));for(const p of data.ports)sel.add(new Option(p.port+' — '+p.description,p.port));if(data.ports.some(p=>p.port===prev))sel.value=prev;}
    if(data.error)message.textContent=data.error;
    else message.textContent=data.ports.length?`${data.ports.length}개 포트 검색됨`:'시리얼 포트가 없습니다. USB 연결을 확인하세요.';
  }
  async function configure(mode){
    if(working||!allowed)return;working=true;disable();message.textContent=mode==='auto'?'USB 포트 검색 및 보드 응답 확인 중…':mode==='disconnect'?'연결 해제 중…':'보드 연결 중…';
    try{const ports=Object.fromEntries(roleIds.filter(r=>inputs[r].value).map(r=>[r,inputs[r].value]));const data=await window.wmmConfigure(mode,ports);for(const b of data.boards)inputs[b.role].value=b.port||'';const n=data.boards.filter(b=>b.state==='connected').length;message.textContent=(mode==='disconnect'?'연결 해제 완료':`${n}/3 보드 연결 완료`)+(data.notes?.length?' · '+data.notes.join(' / '):'');}
    catch(e){message.textContent=e.message;}finally{working=false;disable();}
  }
  panel.querySelector('#hw-auto').onclick=()=>configure('auto');
  panel.querySelector('#hw-connect').onclick=()=>configure('manual');
  panel.querySelector('#hw-disconnect').onclick=()=>configure('disconnect');
  panel.querySelector('#hw-scan').onclick=()=>scan().catch(e=>message.textContent=e.message);
  scan().catch(e=>message.textContent=e.message);
  async function refresh(){
    try {
      const data=await window.wmmHardwareStatus();
      const n=data.boards.filter(b=>b.state==='connected').length;
      mode.textContent=data.busy?'연결 작업 중…':`하드웨어 · ${n}/3 보드 연결`+(data.scene!=='intro'?' · 연결 변경은 인트로에서':'');
      scene=data.busy?'':data.scene;
      allowed=scene==='intro';
      connected=new Set(data.boards.filter(b=>!data.busy && b.state==='connected').map(b=>b.role));
      disable();
      boards.replaceChildren();
      for(const b of data.boards){
        const item=document.createElement('div');item.className='hw-card';
        const row=document.createElement('div');row.className='hw-row';
        const name=document.createElement('strong');name.textContent=names[b.role]||b.role;
        const state=document.createElement('span');state.textContent=labels[b.state]||b.state;state.style.color=colors[b.state]||'#ddd';row.append(name,state);item.append(row);
        const port=document.createElement('p');port.textContent=`${b.port||'시리얼 포트 미선택'} · 115200 baud`;item.append(port);
        const log=document.createElement('div');log.className='hw-log';log.textContent=`최근 RX: ${b.last||'아직 없음'} (${b.count}회)`;item.append(log);
        if(b.error){const err=document.createElement('p');err.className='hw-error';err.textContent=b.error;item.append(err);}boards.append(item);
      }
    } catch(e){scene='';allowed=false;connected.clear();disable();mode.textContent='앱 서버 연결 끊김 · 실행 창 확인';boards.replaceChildren();}
    setTimeout(refresh,700);
  }
  refresh();
})();

(() => {
  const css = document.createElement('style');
  css.textContent = `#hw-toggle,#hw-panel{position:fixed;z-index:99999;font:14px/1.5 system-ui,sans-serif;color:#f4f4f5;background:#18181b;border:1px solid #52525b;box-sizing:border-box}#hw-toggle{right:12px;top:12px;border-radius:8px;padding:7px 12px;cursor:pointer}#hw-panel{right:12px;top:54px;width:min(390px,calc(100vw - 24px));max-height:calc(100vh - 66px);overflow:auto;padding:16px;border-radius:12px;box-shadow:0 8px 36px #0009}#hw-panel[hidden],#hw-toggle[hidden]{display:none}#hw-panel h2{font-size:17px;margin:0 0 4px}#hw-panel p{margin:5px 0;color:#a1a1aa;font-size:12px}#hw-panel .hw-card{padding:10px 0;border-top:1px solid #3f3f46}#hw-panel .hw-row{display:flex;justify-content:space-between;gap:8px;align-items:center}#hw-panel .hw-log{font:12px/1.5 ui-monospace,monospace;color:#ddd;overflow-wrap:anywhere}#hw-panel .hw-error{color:#fda4af;overflow-wrap:anywhere}#hw-panel select{width:100%;background:#27272a;color:#fff;border:1px solid #52525b;padding:6px;border-radius:6px;margin:3px 0 8px}#hw-panel button:disabled{opacity:.45;cursor:default}#hw-panel button{background:#27272a;color:#fff;border:1px solid #52525b;border-radius:6px;padding:4px 8px;cursor:pointer}`;
  document.head.append(css);
  const toggle = document.createElement('button'); toggle.id='hw-toggle'; toggle.textContent='● 하드웨어 · F2';
  const panel = document.createElement('aside'); panel.id='hw-panel'; panel.hidden=true;
  panel.innerHTML='<div class="hw-row"><h2>ESP32 연결 상태</h2><button type="button" id="hw-close">닫기</button></div><p id="hw-mode">연결 상태 확인 중…</p><div class="hw-row"><button id="hw-auto">자동 연결</button><button id="hw-scan">포트 새로고침</button><button id="hw-disconnect">연결 해제</button></div><p id="hw-message" aria-live="polite"></p><div id="hw-selects"></div><button id="hw-connect">선택한 포트 연결</button><div id="hw-boards"></div><p>인트로에서만 연결을 변경할 수 있습니다. 자동 연결은 USB 시리얼 포트에 WHO를 보내 보드 역할을 확인합니다. 포트 열기 시 보드가 재부팅될 수 있습니다.</p><p>최근 수신 신호는 현재 게임 단계와 무관하게 표시됩니다. 전시 화면에서는 F2로 진단창을 숨길 수 있습니다.</p>';
  document.body.append(toggle,panel);
  const mode=panel.querySelector('#hw-mode'), boards=panel.querySelector('#hw-boards');
  const colors={connected:'#86efac',unconfigured:'#a1a1aa',error:'#fda4af',unresponsive:'#fcd34d'};
  const labels={connected:'● 연결됨',unconfigured:'○ 미설정',error:'● 연결 실패',unresponsive:'● 응답 없음'};
  const names={P1:'P1 · 숫자 버튼 / 피에조',P2:'P2 · 숫자 버튼 / 피에조',FX:'FX · LED / 서보 / 미스트'};
  const setOpen = open => {panel.hidden=!open;toggle.hidden=open;};
  toggle.addEventListener('click',()=>setOpen(panel.hidden));
  panel.querySelector('#hw-close').addEventListener('click',()=>setOpen(false));
  function key(e){if(e.key==='F2'){e.preventDefault();e.stopPropagation();setOpen(panel.hidden);}}
  window.addEventListener('keydown',key,true);
  const frame=document.querySelector('#scene');
  function attach(){try{frame.contentWindow.addEventListener('keydown',key,true);}catch(e){}}
  frame.addEventListener('load',attach);attach();
  const message=panel.querySelector('#hw-message');
  const selects=panel.querySelector('#hw-selects');
  const roleIds=['P1','P2','FX'];
  const inputs={};
  for(const role of roleIds){
    const label=document.createElement('label'); label.textContent=role;
    const sel=document.createElement('select'); sel.setAttribute('aria-label',role+' COM 포트');
    sel.add(new Option('미연결','')); inputs[role]=sel;label.append(sel);selects.append(label);
  }
  let working=false, allowed=true;
  function disable(){for(const b of panel.querySelectorAll('button:not(#hw-close), select'))b.disabled=working||!allowed;}
  async function scan(){
    const data=await window.wmmPorts();
    for(const role of roleIds){const sel=inputs[role],prev=sel.value;sel.replaceChildren(new Option('미연결',''));for(const p of data.ports)sel.add(new Option(p.port+' — '+p.description,p.port));if(data.ports.some(p=>p.port===prev))sel.value=prev;}
    if(data.error)message.textContent=data.error;
    else message.textContent=data.ports.length?`${data.ports.length}개 포트 검색됨`:'COM 포트가 없습니다. USB 연결을 확인하세요.';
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
  let first=true;
  async function refresh(){
    try {
      const data=await window.wmmHardwareStatus();
      const n=data.boards.filter(b=>b.state==='connected').length;
      mode.textContent=data.busy?'연결 작업 중…':`하드웨어 · ${n}/3 보드 연결`+(data.scene!=='intro'?' · 연결 변경은 인트로에서':'');allowed=data.scene==='intro'&&!data.busy;disable();
      if(first){first=false;setOpen(true);}
      boards.replaceChildren();
      for(const b of data.boards){
        const item=document.createElement('div');item.className='hw-card';
        const row=document.createElement('div');row.className='hw-row';
        const name=document.createElement('strong');name.textContent=names[b.role]||b.role;
        const state=document.createElement('span');state.textContent=labels[b.state]||b.state;state.style.color=colors[b.state]||'#ddd';row.append(name,state);item.append(row);
        const port=document.createElement('p');port.textContent=`${b.port||'COM 포트 미선택'} · 115200 baud`;item.append(port);
        const log=document.createElement('div');log.className='hw-log';log.textContent=`최근 RX: ${b.last||'아직 없음'} (${b.count}회)`;item.append(log);
        if(b.error){const err=document.createElement('p');err.className='hw-error';err.textContent=b.error;item.append(err);}boards.append(item);
      }
      toggle.textContent=`● 하드웨어 ${n}/3 · F2`;toggle.style.color=n===3?colors.connected:n===0?colors.unconfigured:colors.unresponsive;
    } catch(e){mode.textContent='앱 서버 연결 끊김 · 실행 창 확인';boards.replaceChildren();toggle.textContent='서버 연결 끊김 · F2';toggle.style.color=colors.error;}
    setTimeout(refresh,700);
  }
  refresh();
})();

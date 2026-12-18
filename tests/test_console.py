import unittest
from unittest.mock import Mock, call

from app import DesktopAPI
from hardware_manager import HardwareManager, ROLES


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        self.manager = HardwareManager()
        self.manager.run(Mock())
        self.board = Mock()
        self.board.status.return_value = [dict(role=r, state='connected') for r in ROLES]
        self.manager.current = self.board
        self.test = DesktopAPI(hardware=self.manager).hardware_test

    def test_routing(self):
        self.test('FX', 'servo', 27)
        self.test('FX', 'servo', 14)
        self.test('FX', 'A', 0)
        self.test('FX', 'B', 150)
        self.test('FX', 'off')
        self.test('P2', 'keys')
        self.assertEqual(self.board.send_test.call_args_list, [
            call('FX', 'SERVO_TEST'), call('FX', 'SERVO_TEST 14'), call('FX', 'LED_TEST A 0'),
            call('FX', 'LED_TEST B 150'), call('FX', 'LED_OFF'), call('P2', 'KEYS')])

    def test_virtual_keys_without_board(self):
        self.manager.current = None
        self.manager.set_scene('birthdays')
        self.test('P1', 'key', 0)
        self.manager.screen.controller_event.assert_called_once_with('KEY 1 0')
        with self.assertRaises(ValueError):
            self.test('P1', 'keys')

    def test_rejected_commands(self):
        for args in [('FX', 'servo', 15), ('FX', 'servo', '14'), ('FX', 'B', 151), ('FX', 'A', -1), ('P2', 'servo'), ('P1', 'key', 10)]:
            with self.assertRaises(ValueError):
                self.test(*args)
        self.manager.set_scene('frenzy')
        with self.assertRaises(ValueError):
            self.test('FX', 'servo')
        self.board.send_test.assert_not_called()

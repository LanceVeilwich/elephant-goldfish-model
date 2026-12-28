import unittest
from parlamento.audit import audit_gate
from parlamento.native import NativeEGM
from parlamento.orchestrator import Blocked

class AlphaTests(unittest.TestCase):
    def test_critical_cannot_disappear(self):
        f = [{"id":"F1","reviewer":"a","severity":"Blocker"}]
        self.assertEqual(audit_gate(f,[],[],{},True),"BLOCKED")
        c = {"F1":{"status":"verified_fixed","reviewer":"b","evidence":"test log","test_result":"PASS"}}
        self.assertEqual(audit_gate(f,[],[],c),"AWAITING_HUMAN")
        c["F1"]["reviewer"]="a"
        self.assertEqual(audit_gate(f,[],[],c,True),"BLOCKED")

    def test_native_contract(self):
        calls=[]
        def spawn(**kwargs):
            calls.append(kwargs)
            return "task1"
        def wait(task):
            return dict(task_id=task,completed=True,output=[],tokens=1)
        with self.assertRaises(Blocked):
            NativeEGM(spawn,wait,{},lambda _:True,{})
        bridge=NativeEGM(spawn,wait,{"fork_turns":{}},lambda _:True,{"a":"scope"})
        bridge.run({"reviewer":"a"},100)
        self.assertEqual(calls[0]["fork_turns"],"none")

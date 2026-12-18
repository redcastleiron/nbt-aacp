"""Local fake-NBT tests: no SSH, no vehicle connection."""
import unittest
import check_test89 as c
import nbt_aa_installer as u

M = u.load_manifest()
RT = u.RT_DIR
PL = u.PLUGIN_DIR
class Fake:
    dry_run = True
    def __init__(self):
        self.files = {u.SLOT_INFO:b'running=a\nselected=a\n',
                      u.SLOT_FILE:b'a\n',RT+'/slot-a/version':c.EXPECTED_OLD.encode(),
                      RT+'/slot-a/proven':b''}
        for e in M['files']:
            if e['source'].startswith('plugin/'):
                self.files[e['target']]=e['data'].replace(b'\r\n',b'\n') if e['target'].endswith('.manifest') else e['data']
        self.existing = {'/var/opt/hmi/data/rw','/opt/mm/bin/NmeCmdLine','/opt/mm/lib/cinemo/cinemo_classes.xml'}
    def run(self, command, check=True):
        assert u.reads_only(command), command
        if command.startswith('uname'):
            return 0,b'QNX\nx86pc\n6.5.0\n',b''
        path=command.split("'")[1]
        if command.startswith('cat '):
            d=self.files.get(path)
            return (0,d,b'') if d is not None else (1,b'',b'')
        if command.startswith('test '):
            return (0 if path in self.files or path in self.existing else 1),b'',b''
        if command.startswith('ls '):
            return 0,b'version\n',b''
        raise AssertionError(command)
class Checks(unittest.TestCase):
    def test_preserves_a(self):
        self.assertEqual(c.check(Fake(),M,lambda _:None),('a','b'))
    def test_no_running(self):
        n=Fake(); n.files[u.SLOT_INFO]=b'running=none\nselected=a\n'
        with self.assertRaises(RuntimeError): c.check(n,M,lambda _:None)
    def test_selected_mismatch(self):
        n=Fake(); n.files[u.SLOT_FILE]=b'b\n'
        with self.assertRaises(RuntimeError): c.check(n,M,lambda _:None)
    def test_unknown_version(self):
        n=Fake(); n.files[RT+'/slot-a/version']=b'unknown'
        with self.assertRaises(RuntimeError): c.check(n,M,lambda _:None)
    def test_unproven(self):
        n=Fake(); n.files[RT+'/slot-a/unproven']=b''
        with self.assertRaises(RuntimeError): c.check(n,M,lambda _:None)
    def test_occupied(self):
        n=Fake(); n.existing.add(RT+'/slot-b')
        with self.assertRaises(RuntimeError): c.check(n,M,lambda _:None)
    def test_loader_mismatch(self):
        n=Fake(); n.files[PL+'/libNbtAndroidAuto.so']=b'other'
        with self.assertRaises(RuntimeError): c.check(n,M,lambda _:None)
if __name__=='__main__': unittest.main()

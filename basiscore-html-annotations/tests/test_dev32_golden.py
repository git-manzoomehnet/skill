"""Run the actual portable CLI twice with different hash seeds, compare golden bytes."""
import os,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests/fixtures/dev32'
class PortableGolden(unittest.TestCase):
    def test_cli_reproducibility_and_golden(self):
        def snapshot(path):return {p.relative_to(path).as_posix():p.read_bytes() for p in path.rglob('*') if p.is_file()}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); reviews=[]; outputs=[]
            for seed in ('1','73'):
                r=root/('review'+seed); o=root/('out'+seed); env={**os.environ,'PYTHONHASHSEED':seed}
                def run(*args):subprocess.run([sys.executable,str(ROOT/'scripts/run_project.py'),*map(str,args)],env=env,check=True,capture_output=True)
                run('analyze',FIX/'front',FIX/'plan.json',r);run('convert',r,FIX/'answers.json',o);run('verify',o)
                reviews.append(snapshot(r));outputs.append(snapshot(o))
            self.assertEqual(reviews[0],reviews[1]);self.assertEqual(outputs[0],outputs[1]);self.assertEqual(outputs[0],snapshot(FIX/'expected'))
            self.assertNotIn(b'Product B',outputs[0]['products.bc'])

"""The promises of this repository, checked with an invented source and invented keys."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SECRET = 'private-detail-of-the-source'


def run_job(text, job='checks'):
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp, 'src')
        folder = src / '.github' / 'workflows'
        folder.mkdir(parents=True)
        (folder / 'ci.yml').write_text(text)
        out = subprocess.run([sys.executable, ROOT / 'bin/run-job.py', '--workflow', 'ci.yml', '--job', job, '--label', job, '--src', src, '--log', f'{tmp}/log',
                              '--result', f'{tmp}/result', '--sha', 'a' * 40, '--node', '24', '--python', '3.12'],
                             capture_output=True, text=True, env={**os.environ, 'RUNNER_TEMP': tmp})
        return out, pathlib.Path(tmp, 'log').read_text(), json.loads(pathlib.Path(tmp, 'result').read_text())


def steps(*items):
    return yaml.safe_dump({'jobs': {'checks': {'steps': list(items)}}})


class Runner(unittest.TestCase):
    def test_a_pass_shows_one_line_and_keeps_the_rest_private(self):
        out, log, result = run_job(steps({'run': f'echo {SECRET}; echo "/opt/tool" >> "$GITHUB_PATH"'}, {'run': f'echo "$PATH" | grep -q /opt/tool; echo {SECRET} >&2'}))
        self.assertEqual((out.returncode, result['state'], result['steps_ok']), (0, 'success', 2))
        self.assertEqual(len(out.stdout.strip().splitlines()), 1)
        self.assertNotIn(SECRET, out.stdout + out.stderr)
        self.assertIn(SECRET, log)

    def test_a_failure_stops_the_job(self):
        out, log, result = run_job(steps({'run': f'echo {SECRET}; false | cat'}, {'run': 'echo never'}))
        self.assertEqual((out.returncode, result['state']), (1, 'failure'))
        self.assertNotIn(SECRET, out.stdout + out.stderr)
        self.assertNotIn('\nnever', log)

    def test_what_it_does_not_know_is_an_error_before_anything_runs(self):
        for step in ({'uses': 'someone/action@v1'}, {'run': 'echo ${{ secrets.X }}'}, {'uses': 'actions/setup-node@v4', 'with': {'node-version': 22}}, {'run': 'x', 'if': 'github.actor'}):
            out, log, result = run_job(steps({'run': 'echo first'}, step))
            self.assertEqual((out.returncode, result['state']), (1, 'error'), step)
        self.assertEqual(run_job(steps({'run': 'true'}), 'other')[2]['state'], 'error')

    def test_scripts_refuse_a_wrong_commit_and_a_missing_key(self):
        def fetch(**env):
            with tempfile.TemporaryDirectory() as tmp:
                return subprocess.run(['bash', ROOT / 'bin/fetch-source.sh', f'{tmp}/src', f'{tmp}/log'], capture_output=True, text=True, env={'PATH': os.environ['PATH'], 'RUNNER_TEMP': tmp, **env})
        good = {'SHA': 'a' * 40, 'SOURCE_REPO': 'some/where', 'SOURCE_KEY': 'not a key'}
        for wrong in ({'SHA': 'main'}, {'SHA': 'a' * 39 + ';'}, {'SOURCE_REPO': 'x'}, {'SOURCE_KEY': ''}, {}):
            out = fetch(**{**good, **wrong})
            self.assertNotEqual(out.returncode, 0)
            self.assertLessEqual(len((out.stdout + out.stderr).strip().splitlines()), 1)

    def test_the_workflows_stay_closed(self):
        for path in (ROOT / '.github/workflows').glob('*.yml'):
            doc = yaml.safe_load(path.read_text())
            self.assertEqual(doc['permissions'], {}, path.name)
            self.assertLessEqual(set(doc[True]), {'workflow_dispatch', 'schedule', 'push'}, path.name)
            text = path.read_text()
            if 'push' in doc[True]:
                self.assertNotIn('{{ secrets.', text)
            self.assertNotIn('upload-artifact', text)
            for job in doc['jobs'].values():
                holders = [s for s in job['steps'] if '{{ secrets.' in json.dumps(s)]
                self.assertNotIn('{{ secrets.', json.dumps(job.get('env') or {}))
                for step in job['steps']:
                    if 'uses' in step:
                        self.assertRegex(step['uses'], r'@[0-9a-f]{40}$')
                self.assertTrue(all('run-job.py' not in s['run'] for s in holders))


if __name__ == '__main__':
    unittest.main()

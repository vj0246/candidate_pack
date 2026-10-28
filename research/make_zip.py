"""Build the submission zip: strategy files, report, failed ideas, requirements. No data, no harness."""
import argparse
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['task1.py', 'task2.py', 'report.pdf', 'failed_ideas.md', 'requirements.txt']

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('--out', default=ROOT)
    a = ap.parse_args()
    path = os.path.join(a.out, '%s.zip' % a.name)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            z.write(os.path.join(ROOT, f), f)
    print(path)

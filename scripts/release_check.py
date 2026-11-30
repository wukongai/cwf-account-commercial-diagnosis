#!/usr/bin/env python3
from pathlib import Path
import hashlib, re, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / 'skills' / 'cwf-account-commercial-diagnosis'
required = [PKG/'SKILL.md', PKG/'skill.contract.yaml', PKG/'references/six-question-method.md', PKG/'references/positioning-interview.md', PKG/'references/account-record.md', PKG/'scripts/validate_methods.py', PKG/'tests/test_contract.py', PKG/'tests/test_methods.py']
missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
if missing:
    print('FAIL missing:', ', '.join(missing)); sys.exit(1)
text = (PKG/'SKILL.md').read_text(encoding='utf-8')
for term in ('访谈模式', '定位卡', '一句话一致性检查', '不自动注册', '不自动发布'):
    if term not in text:
        print('FAIL missing term:', term); sys.exit(1)
for rel in re.findall(r'\]\(([^)]+)\)', text):
    if rel.startswith(('http://','https://','#')): continue
    if not (PKG/rel).is_file():
        print('FAIL broken link:', rel); sys.exit(1)
for p in ROOT.rglob('*'):
    if p.is_file() and ('.git' not in p.parts):
        s=p.read_text(encoding='utf-8', errors='ignore')
        if re.search(r'(?i)(gh[pousr]_[A-Za-z0-9]{20,}|BEGIN (RSA|OPENSSH|PRIVATE) KEY|(^|/)\.env($|\.)|/Users/[^/]+/Documents)', s):
            print('FAIL sensitive/path-like content:', p.relative_to(ROOT)); sys.exit(1)
print('OK: package structure, links, boundaries, and secret/path scan')

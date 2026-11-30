#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
assert (ROOT/'SKILL.md').is_file()
text=(ROOT/'SKILL.md').read_text(encoding='utf-8')
for term in ['账号目标','目标用户与价值','个人基础与差异','赛道、账号角色与经营模式','内容与表达形式','商业承接','资料不足','不自动注册','不自动发布']:
    assert term in text, term
for term in ['访谈模式', '定位卡', '一句话一致性检查', 'positioning-interview.md']:
    assert term in text, term
contract=(ROOT/'skill.contract.yaml').read_text(encoding='utf-8')
for term in ['inputs:', 'outputs:', 'stops:', 'forbidden:', 'approvals:']:
    assert term in contract, term
assert 'psychological_diagnosis' in contract
assert 'blank:' in contract and 'existing:' in contract
assert '不要用于已有账号历史表现诊断' not in text
assert '不负责：已有账号历史数据诊断' not in text
for relative in re.findall(r'\]\(([^)]+)\)', text):
    assert (ROOT / relative).is_file(), relative
registry=json.loads((ROOT/'references/methods/registry.json').read_text(encoding='utf-8'))
assert set(registry['core_fields']) == {
    'account_goal', 'user_value', 'personal_basis', 'sector_type',
    'content_expression', 'business_handoff'
}
assert '已有账号差距' in (ROOT/'references/report-template.md').read_text(encoding='utf-8')
assert (ROOT/'references/positioning-interview.md').is_file()
assert (ROOT/'examples/positioning-card.md').is_file()
print('OK: account commercial diagnosis contract and six-question boundaries')

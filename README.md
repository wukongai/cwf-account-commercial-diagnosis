# cwf-account-commercial-diagnosis

账号商业诊断 Skill：帮助内容创作者、个人 IP 和内容团队梳理账号目标、目标用户、个人基础、赛道与经营模式、内容表达和商业承接。

当前版本：`0.3.0`。

## 能力范围

- 空白起号与已有账号复诊两条入口。
- 单问单答定位访谈与局部问题排查。
- 六问定位分析、定位卡和一句话一致性检查。
- 事实、自述、推断、假设与未知分层。
- 按授权保存、增量更新和复用账号档案。
- 不自动注册、发布、联系客户或批量抓取；不做心理诊断、治疗建议或增长保证。

## 普通用户安装

使用标准 Skills CLI：

```bash
npx skills add wukongai/cwf-account-commercial-diagnosis --skill cwf-account-commercial-diagnosis
```

安装范围由 CLI 交互选择。完整使用提示词和宿主差异见 [安装与使用手册](docs/INSTALL.md)。

公开仓库：<https://github.com/wukongai/cwf-account-commercial-diagnosis>

## 本地开发安装

在本仓库根目录执行：

```bash
npx skills add . --skill cwf-account-commercial-diagnosis --copy --yes
```

如果本机没有 `npx skills`，可以把 `skills/cwf-account-commercial-diagnosis/` 复制到目标项目的 `.agents/skills/` 或对应宿主的项目 Skill 目录，再运行测试。

## 验证

```bash
python3 -B scripts/release_check.py
python3 -B skills/cwf-account-commercial-diagnosis/tests/test_contract.py
python3 -B skills/cwf-account-commercial-diagnosis/tests/test_methods.py
```

验证通过表示包结构、链接、契约和方法登记完整；不代表真实账号效果、内容表现或成交结果已经验证。

## 文档

- [安装与使用手册](docs/INSTALL.md)
- [发布检查清单](docs/RELEASE-CHECKLIST.md)
- [本地安装验证记录](docs/INSTALL-VERIFICATION.md)

## 维护来源

CWF 项目内的 `.agents/skills/cwf-account-commercial-diagnosis/` 是项目运行副本；本仓库是对外分发副本。两边更新时必须同步并重新运行发布检查。

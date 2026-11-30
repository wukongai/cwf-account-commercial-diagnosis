# 发布检查清单

1. `VERSION`、`skill.contract.yaml`、`CHANGELOG.md` 版本一致。
2. 包目录包含 `SKILL.md`、`references/`、`examples/`、`scripts/` 和 `tests/`。
3. `SKILL.md` 的相对链接全部存在。
4. 契约回归和方法登记回归通过。
5. 发布检查未发现凭证、`.env`、用户绝对路径或外联脚本。
6. 在一次性目录完成本地干净安装 smoke test。
7. 从公开远程 URL 重跑安装内容核验。
8. 只有远程安装和回归均通过，才在公众号或手册中提供领取路径。

公开仓库地址：<https://github.com/wukongai/cwf-account-commercial-diagnosis>。GitHub 创建和推送需要用户有效的 GitHub 授权；不在本检查脚本中读取或写入凭证。

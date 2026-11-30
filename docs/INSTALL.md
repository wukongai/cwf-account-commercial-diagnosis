# 账号商业诊断 Skill：下载、安装与使用

## 1. 下载与安装

在终端执行：

```bash
npx skills add wukongai/cwf-account-commercial-diagnosis --skill cwf-account-commercial-diagnosis
```

按提示选择 Codex、Claude Code 或其他宿主，以及 project 或 global 安装范围。普通使用建议选择 project。

本地测试才使用：

```bash
npx skills add /绝对路径/cwf-account-commercial-diagnosis --skill cwf-account-commercial-diagnosis --copy --yes
```

## 2. 开始使用

安装后，在目标项目中新开会话，发送下面任意一条提示词。

**准备起号：**

> 请使用账号商业诊断 Skill，进入定位访谈模式，帮我梳理商业定位和账号定位。每次只问一个会改变判断的问题，最后输出定位卡、一句话检查和下一步验证动作。

**已有账号复诊：**

> 请使用账号商业诊断 Skill，按已有账号入口排查我的账号卡点。下面是账号简介、近期内容和问题：［粘贴资料］。请区分事实与待验证假设，再给出保留、调整或暂缓建议。

## 3. 结果与边界

Skill 会输出六问分析、定位卡和验证安排；资料不足时会标注未知，不会编造市场规模、粉丝、转化率、资质或效果。

不要提供可识别的来访者资料、密码、token、cookie、私钥或 `.env` 文件。Skill 不做心理诊断或治疗建议，也不会自动注册、发布或联系客户。

## 4. 自检

安装后可对 AI 说：

> 请确认当前工作空间已加载 `cwf-account-commercial-diagnosis`，并能读取 `SKILL.md`、`references/` 和 `tests/`。

当前版本：`0.3.0`。真实账号效果仍需单独试跑。

公开仓库：<https://github.com/wukongai/cwf-account-commercial-diagnosis>

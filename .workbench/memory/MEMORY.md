# 冷记忆

只记录稳定决定、偏好、踩坑和未完成项；新条目置顶。不要写秘密或流水账。

## 2026-12-14 · CANONRIG 首版边界
- CANONRIG 是治理脚手架持续优化闭环，不是神经网络训练。
- 冻结评分口径先于候选改进；未知不得自动绿，硬阻断不得由分数掩盖。
- 两个外部目录始终只读；case 只采用冷 ZIP，不读取 local binding 或秘密。
- 样本治理层 PASS 不等于被样本项目的 provider、GUI、容量或生产 PASS。

## 2027-01-02 · Runner 镜像与本机 autocrlf
- 决定/事实：工作流显式固定 `ubuntu-24.04` / `windows-2025`；CPython 3.11.9 在 setup-python 的版本清单中没有 26.04 的构建。本机全局 `core.autocrlf=true`，在本仓库变基要用 `git -c core.autocrlf=false rebase`。
- 证据：2027-01-02 首轮远端 CI（Windows 通过，Linux 在 `setup-python` 失败）；本地变基中断与 28 个 CRLF 工作副本的恢复过程见 `LOG.md`。
- 完整性边界：固定镜像之后的远端结论以 GitHub Actions 记录为准；没有在 macOS 上运行。
- 下一步：升级 Python 前先核对版本清单；每次提交或推送前运行 `scripts/check_bytes.py`。

## `<YYYY-MM-DD>` · `<主题>`
- 决定/事实：
- 证据：
- 完整性边界：
- 下一步：

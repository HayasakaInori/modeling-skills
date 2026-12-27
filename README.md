# Modeling Skills · 角色建模

把能复用的造型判断与具体部位的操作分开。当前可独立安装的入口是 **[已有雕刻发优化](hair/optimization/optimize-sculpted-hair/SKILL.md)**。

| 分区 | 什么时候打开 | 当前形式 |
|---|---|---|
| [通用](common/) | 对齐参考、检查光顺、理解搭接、设计有效对照 | 跨部位参考 |
| [头发 / 优化](hair/optimization/) | 有可沿用的三维发型，想调整头型、发束、搭接或细节 | 可安装 Skill，附追缝工具 |
| [头发 / 从零建模](hair/from-scratch/) | 只有立绘、指定视图或空白头壳，需要独立推断发型体积 | 任务定义与验证计划，尚未发布 Skill |
| [脸部](face/) | 明确要检查或改动脸型、眼睑、口周与表情 | 独立参考，优化头发时不加载 |

## 选择入口

按**实际沿用了什么**判断。[头发分区](hair/)列出了从截图评估、局部重画到仅凭参考起模的区别。即使所有顶点都重建过，只要复用了原发型的截面或控制网，仍按优化看待。

## 安装与使用

用有仓库访问权限的账号克隆后，只需复制 `hair/optimization/optimize-sculpted-hair` 整个目录。以下命令在仓库根执行，已有同名目录时会停下，避免覆盖本地修改。

```sh
(
  set -eu
  target="${CODEX_HOME:-$HOME/.codex}/skills/optimize-sculpted-hair"
  if [ -e "$target" ] || [ -L "$target" ]; then
    echo "已有同名 Skill，请先比较版本" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$target")"
  cp -R hair/optimization/optimize-sculpted-hair "$target"
)
```

在能看到该 Skill 的会话中，可以直接这样用。

> 用 $optimize-sculpted-hair 检查这版头雕。优先看斜后方的体量和顶部接头。先只评估，指出要保留什么、下一步改哪一层。

> 用 $optimize-sculpted-hair 在副本上修这撮刘海。锁住脸、眼睛、头位和花饰。给同机位原版、候选和没参与调形的斜角。

只装这一份即可使用。追缝工具使用 Python 3.9 及以上版本的标准库，可以单独运行。Skill 本身提供建模和判断步骤，实际改动网格还需要可用的建模工具与授权资产。仓库不附带角色模型、贴图或私有工程。

## 核查范围

[历史对照与本地测试方法](hair/optimization/README.md)列出哪些判断有案例支持、哪些仍须人工看图。这里没有把局部回测扩大为整头通过、跨角色泛化或实体制造承诺。

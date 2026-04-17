# Git 使用说明

这个仓库当前按“`demo/` 是主要代码目录”来管理。

## 当前策略

- 版本管理的核心目录：`demo/`
- 根目录下其他材料、PPT、PDF、临时目录默认不纳入版本控制
- 运行生成的输出目录默认忽略：
  - `demo/code/outputs/`
  - `demo/code/outputs_人格修改之后_A实验/`
  - `demo/code/outputs_人格修改之后_B实验/`
  - `demo/code/outputs_人格修改之后_混合实验/`

这样做的目的：

- 让提交更聚焦在代码和配置
- 避免把大量结果文件、缓存和临时产物一起提交
- 后面回看版本时更清楚

## 常用命令

查看状态：

```bash
git status
```

只看 `demo` 里的改动：

```bash
git status -- demo
```

把主代码加入暂存区：

```bash
git add demo
```

提交一次修改：

```bash
git commit -m "feat: update demo experiment logic"
```

## 推荐提交习惯

建议按下面几类拆分提交：

- `feat:` 新功能或新实验逻辑
- `fix:` 修 bug 或修结果口径
- `docs:` 更新 md、说明文档、论文结果整理
- `refactor:` 重构但不改变结果含义

例如：

```bash
git commit -m "feat: add persona revision support"
git commit -m "docs: add revised paper-style results notes"
git commit -m "fix: align P3 case plots with GCR and SSA definitions"
```

## 每次修改都提交记录

从现在开始，建议按“做完一轮可独立解释的修改就提交一次”的方式管理。

推荐最小粒度：

- 改一组代码逻辑，提交一次
- 改一组文档整理，提交一次
- 改一批图表或结果脚本，提交一次

不建议把很多彼此无关的修改混在一个提交里。

仓库已经提供提交模板：

```bash
git commit
```

会自动带出一个结构化模板，方便填写：

- 改了什么
- 为什么改
- 影响范围

如果只是简单提交，也可以继续直接写单行：

```bash
git commit -m "docs: update revised case-study notes"
```

## 如果以后要把实验结果也纳入 Git

可以编辑根目录 `.gitignore`，删除这些输出目录的忽略规则，然后再执行：

```bash
git add demo/code/outputs_人格修改之后_A实验
git add demo/code/outputs_人格修改之后_B实验
git add demo/code/outputs_人格修改之后_混合实验
```

如果结果文件特别大，后面更推荐用 Git LFS，而不是直接塞进普通 Git 历史。

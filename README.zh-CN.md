<img src="docs/media/icon.png" width="80" height="80" alt="RunCat Runner Kit 图标">

# RunCat Runner Kit

[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/19007/badge)](https://www.bestpractices.dev/en/projects/19007/passing)

[项目官网](https://frankonxy.github.io/runcat-runner-kit/) · [English](README.md) · [版本下载](https://github.com/FrankOnXY/runcat-runner-kit/releases/latest) · [问题反馈](https://github.com/FrankOnXY/runcat-runner-kit/issues)

[参与贡献](CONTRIBUTING.md) · [报告安全问题](SECURITY.md) · [版本变更](CHANGELOG.md) · [质量检查](docs/quality-checks.md)

[架构](docs/architecture.md) · [安全设计与验证](docs/assurance.md) · [升级指南](docs/upgrade.md) · [维护流程](docs/maintenance.md) · [路线图](docs/roadmap.md)

[项目治理](GOVERNANCE.md) · [行为准则](CODE_OF_CONDUCT.md) · [核验发布签名](docs/signatures.md)

RunCat Runner Kit 是用于准备 RunCat Neo 自定义跑者的独立命令行工具。它校验跑者元数据和动画帧，生成可导入的 ZIP，并输出循环播放的 APNG 预览。它也支持解包编辑、投稿预检和发行构件完整性验证。文件处理在本地完成。

## 安装

Runner Kit 0.7.0 需要 Python 3.11 或更新版本，安装时会自动安装 Pillow 13。仍在使用 Python 3.10 的用户请先[创建新环境](docs/upgrade.md#move-from-python-310)。从 [GitHub Releases](https://github.com/FrankOnXY/runcat-runner-kit/releases/latest) 下载 wheel，建议安装到虚拟环境。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install ./runcat_runner_kit-0.7.0-py3-none-any.whl
runnerkit --help
```

从源码安装时，在仓库根目录执行 `python -m pip install .`。导入跑者需要 macOS 上的 RunCat Neo。

## 快速开始

使用仓库附带的[「镜僧跑步」样例](examples/lens-monk-run.zip)，可完整体验校验、预览和打包。

```sh
runnerkit check examples/lens-monk-run.zip
runnerkit preview examples/lens-monk-run.zip preview.png --duration 32
runnerkit extract examples/lens-monk-run.zip lens-monk-run
runnerkit pack lens-monk-run lens-monk-run.zip
```

<img src="docs/media/lens-monk-preview.png" width="152" height="144" alt="镜僧跑步的 24 帧动画预览">

样例已用 RunCat Neo 1.3.0 的原生导入代码验证。在应用中选择 **设置 → 跑者 → 添加自定义跑者 → 从 ZIP 导入**，打开生成的文件。

[39 秒使用视频](https://frankonxy.github.io/runcat-runner-kit/#tutorial)展示实际命令输出。[构件下载](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.7.0)提供导入 ZIP、投稿目录、绘制源码和校验和。

## 离线编排动画

[Loop Studio](docs/studio.md) 随当前源码提供。请在新的虚拟环境里运行 `python -m pip install .`，已发布的 0.7.0 安装包尚未包含这组命令。

```sh
runnerkit studio examples/lens-monk-run.zip studio.html --duration 32
```

用浏览器打开 `studio.html`，选中一帧并点击 **Start here** 可改变起跑姿势。用 **Hold +1** 延长停顿，或用 **Reverse** 倒放。**Speed** 仅改变试跑速度，**Frame duration** 设置导出预览的每帧毫秒数。点击 **Save recipe**，把下载的 JSON 移到 HTML 所在目录，再从同一目录运行以下命令。

```sh
runnerkit apply-loop examples/lens-monk-run.zip edited < lens-monk-run.loop.json
runnerkit check-delivery edited
```

输出到全新的 `edited` 文件夹。导入 RunCat Neo 时选择其中的 ZIP。重新打开编排时，使用原始素材和保存的 JSON。

## 比较两版跑者

该命令需要 0.7.0 或更高版本。如果发行页仍显示旧版，可按[源码安装指南](CONTRIBUTING.md#set-up-a-checkout)在新环境中试用。用上一步生成的 ZIP 与原始样例对比。

```sh
runnerkit compare examples/lens-monk-run.zip lens-monk-run.zip --fail-on-change
```

重新打包后应返回 0。若元数据、标识或解码后的画面发生变化，返回 3。使用 [JSON 报告](docs/compare.md) 定位变化的帧。

**源码预览功能**。从当前仓库安装后，在命令末尾加上 `--html review.html` 即可生成[离线对照页](docs/compare.md#review-frames-offline)。可以逐帧对照、播放差异、检查跨首尾的停顿。请在两个输入目录之外选择一个新文件。已发布的 0.7.0 安装包仅支持文本和 JSON 报告。

## 命令和格式

| 命令 | 输入 | 输出 |
| --- | --- | --- |
| `check SOURCE [--preview FILE] [--json]` | 跑者目录或 ZIP | 跑者名称、帧数、尺寸和渲染类型。可附带校验 APNG 像素和时长。使用 --json 输出结构化报告。失败时退出码为 1。 |
| `pack DIRECTORY OUTPUT.zip` | 跑者目录 | 包含元数据和有序帧的导入 ZIP。 |
| `gallery SOURCE DIRECTORY` | 跑者目录或 ZIP | Gallery 投稿目录，含帧、元数据和 APNG。 |
| `preview SOURCE OUTPUT.png` | 跑者目录或 ZIP | 循环 APNG。每帧时长默认 48 毫秒，可在 20–1000 毫秒内设置。 |
| `extract SOURCE.zip DIRECTORY` | 导入 ZIP | 解包为可编辑目录，保留原始元数据和帧。 |
| `gallery-check DIRECTORY [--manifest FILE] [--json]` | Gallery 投稿目录 | 校验布局、APNG 帧顺序和时长，可选核对清单。 |
| `verify-release DIRECTORY [--version VERSION] [--commit SHA]` | 完整下载目录 | 校验构件清单、字节数和 SHA-256 摘要。 |

自制跑者的目录名使用小写字母、数字和连字符。把元数据保存为 `metadata.json`，把帧放在 `frames/`，从 `<目录名>-frame-0.png` 开始连续编号。每个跑者需要 2–30 帧，所有帧尺寸一致，高 36 像素，宽 10–100 像素，并采用非隔行 PNG。元数据包含作者、十种语言的名称、渲染类型和 Gallery 支持的标签。

输出文件或目录须为新路径。预览会保留重复帧和完全透明帧的时长。向 Gallery 投稿前，请运行上游校验器并遵循[投稿说明](https://github.com/runcat-dev/RunnerGallery/blob/main/CONTRIBUTING.md)。

## 创作和批量验收

先生成元数据，再把 PNG 按播放顺序交给组装命令。模板会用同一个名字填充十个语言字段，投稿前可逐项翻译。

    runnerkit init-metadata metadata.json --title Scout --author Creator --tag human
    runnerkit assemble scout --metadata metadata.json --frames pose-a.png pose-b.png
    runnerkit analyze scout
    runnerkit rename scout scout-original
    runnerkit batch-check scout scout-original --unique-slugs --format table

分析命令可附带 APNG，核对帧和循环时长。批量命令可用 --gallery 预检整组投稿目录。只下载一个发行构件时，将它与 RELEASE-MANIFEST.json 和 SHA256SUMS 放在同一目录，用 --asset 指定构件名验证。

## 开发与发布

安装包后运行 `python -m unittest discover -s tests -v`。GitHub Actions 在 Ubuntu 上运行 Python 3.11、3.12、3.14 测试，在 Windows 上运行 Python 3.12 测试，并用 macOS ImageIO 解码样例。推送版本标签后，发布流程使用该提交在 main 分支通过 CI 的同一组构件。

参见 [0.4 迭代记录](docs/iterations-v0.4.md)、[跑者验收标准](docs/runner-quality.md)和[维护者指南](docs/maintainer-guide.md)。

反馈时请提供命令、Python 版本、完整报错和可分享的最小样例。项目使用 [MIT 许可证](LICENSE)。

## 交付跑者

一次生成导入 ZIP、Gallery 投稿目录和验收报告。将整个目录交给接收方后，可用校验命令复核实际拿到的文件。

    runnerkit deliver examples/lens-monk-run.zip delivery --duration 32
    runnerkit check-delivery delivery

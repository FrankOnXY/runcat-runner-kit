# v0.3.0 的 20 轮迭代

从 v0.2.0 到 v0.3.0 的变更在同一个发布分支完成。

| 轮次 | 交付 | 提交 |
| --- | --- | --- |
| 1 | 明确上游要求、质量验收与产品参考 | [`7401489`](https://github.com/FrankOnXY/runcat-runner-kit/commit/74014898b0ce41d456974810ad154f0d76890179) |
| 2 | 把原始跑者绘制源码纳入版本控制 | [`48ab258`](https://github.com/FrankOnXY/runcat-runner-kit/commit/48ab2584f9c3bceab06199b73814f757c864ab2a) |
| 3 | 改进支撑腿转换，提升到 24 帧 | [`b8c8a52`](https://github.com/FrankOnXY/runcat-runner-kit/commit/b8c8a52da61994b573804ee62d8cac37f0519626) |
| 4 | 提高原尺寸下的眼镜与衣袍对比度 | [`530b341`](https://github.com/FrankOnXY/runcat-runner-kit/commit/530b34128a93360c4d020c09b9445bb349179ab1) |
| 5 | 增加独立摆动的衣襟和镜片反光 | [`8fe10ed`](https://github.com/FrankOnXY/runcat-runner-kit/commit/8fe10edfb4352976e99429aa4099af9b3a916349) |
| 6 | 统一透明画布，对半透明边缘去晕 | [`4cd240e`](https://github.com/FrankOnXY/runcat-runner-kit/commit/4cd240e47d89d0520e11b59ceae97e265e6c5b19) |
| 7 | 添加 Gallery 投稿目录导出命令 | [`6fd25db`](https://github.com/FrankOnXY/runcat-runner-kit/commit/6fd25db4a47d10c1d220c362e2e11f8f2fabff98) |
| 8 | 核对 APNG 逐帧像素与统一时长 | [`338389e`](https://github.com/FrankOnXY/runcat-runner-kit/commit/338389e23b05a8fbc813076c455b5c56173f5e65) |
| 9 | 量化循环接缝与透明边角 | [`bacf91a`](https://github.com/FrankOnXY/runcat-runner-kit/commit/bacf91a46178cd7b87617d73066e8e17ba34350d) |
| 10 | 兼容常规 ZIP 的 frames 目录标记 | [`75ba61a`](https://github.com/FrankOnXY/runcat-runner-kit/commit/75ba61ae2128b40f7b991c610db007360c53b37a) |
| 11 | 自动生成跑者、投稿、源码与校验文件 | [`ae066d5`](https://github.com/FrankOnXY/runcat-runner-kit/commit/ae066d54264a9d0a7a80a42eac586ee37f7b7450) |
| 12 | 纳入新版样例，增加端到端回归测试 | [`54550bc`](https://github.com/FrankOnXY/runcat-runner-kit/commit/54550bcad0078200b152375adaa5c171029502bf) |
| 13 | 搭建项目官网与构件入口 | [`5e5a02e`](https://github.com/FrankOnXY/runcat-runner-kit/commit/5e5a02e440e7083964c59d8621b0d30eee08ab3e) |
| 14 | 增加响应式设计、速度和明暗背景控件 | [`0510a9a`](https://github.com/FrankOnXY/runcat-runner-kit/commit/0510a9a72d498ba052be939d94232d6d7a2b960b) |
| 15 | 补齐英文内容和版本化下载地址 | [`c63069d`](https://github.com/FrankOnXY/runcat-runner-kit/commit/c63069d2f2bfe879d0665ae9501432ee1c211726) |
| 16 | 生成 39 秒使用视频并使用真实命令输出 | [`5ec05fe`](https://github.com/FrankOnXY/runcat-runner-kit/commit/5ec05fea819374471b2c7f5ddede5fb0840788a9) |
| 17 | 提供双语字幕与文字教程 | [`c2cbdb6`](https://github.com/FrankOnXY/runcat-runner-kit/commit/c2cbdb6091e693ea20290e2e274aa71ee4b1ae8f) |
| 18 | 部署 GitHub Pages 自动发布流程 | [`cb50c98`](https://github.com/FrankOnXY/runcat-runner-kit/commit/cb50c985e161f50983b05c223e811c1f5fd85ed1) |
| 19 | 加入 macOS 图像校验和构件发行门槛 | [`8c2b2fb`](https://github.com/FrankOnXY/runcat-runner-kit/commit/8c2b2fbdeaa2bb4932592721d0aa049a4db1226b) |
| 20 | 完成 v0.3.0 的正式文档与发布交接 | [v0.3.0 历史](https://github.com/FrankOnXY/runcat-runner-kit/compare/v0.2.0...v0.3.0) |

## 验收

- 24 帧均不同，画布 36 × 36 px，单帧 32 ms，一圈 768 ms。
- Gallery 官方校验器通过。RunCat Neo 1.3.0 的原生导入代码逐帧验证名称、尺寸和顺序。
- 运行 GitHub Actions 可查看 Python、macOS ImageIO、构件生成与网站发布结果。
- 循环接缝的透明度变化为 3.01%，小于本动画相邻帧变化的最大值 4.44%。

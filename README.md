# 私人定制表情包

一个跨平台、跨 Agent 环境使用的个人表情包 Skill：根据一张经授权的人像照片、聊天场景和语气，生成统一人物形象的静态表情包，并输出 240×240 PNG、网格预览图和 ZIP 压缩包。

## 特点

- 每套默认完整生成 20 张，覆盖常用反应和身份特色表达
- 支持工作群、朋友聊天、家庭群、情侣聊天等场景
- 保持整套图片的人物特征和画风一致
- 支持中文文字叠加、文件压缩、网格预览和 ZIP 打包
- 支持后续的情绪变异与情绪融合
- 不绑定 TRAE、Codex、Claude Code 或某个固定图像模型

## 运行条件

- Python 3.9 或更高版本
- Pillow 10 或更高版本
- 能查看参考图片并生成或编辑图片的 Agent 环境

安装脚本依赖：

```bash
python3 -m pip install -r requirements.txt
```

## 项目结构

```text
personal-emoji-maker/
├── SKILL.md
├── README.md
├── LICENSE
├── requirements.txt
└── scripts/
    ├── postprocess.py
    └── package.py
```

## 后处理

```bash
python3 scripts/postprocess.py \
  --input raw.png \
  --text "收到" \
  --output final.png
```

脚本会居中裁剪图片、缩放至 240×240、叠加白字黑描边，并检查文件大小。支持常见的 macOS、Windows 和 Linux 中文字体；也可以通过 `--font` 手动指定字体。

## 打包

把最终 PNG 放在单独目录后运行：

```bash
python3 scripts/package.py \
  --input-dir ./emoji_output \
  --output-dir ./emoji_output \
  --expected-count 20
```

输出：

- `sticker_pack.zip`
- `preview_grid.png`

## 隐私

请只使用本人照片或已获得明确授权的人像。最终压缩包不应包含原始照片、临时文件或其他个人资料。

## License

[MIT](LICENSE)

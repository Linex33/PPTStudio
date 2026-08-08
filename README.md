# Portable PPT Studio

一个供个人使用的便携 PPT 生成工具骨架：PySide6 桌面端，支持从 PDF、Word、Excel、网页、纯文本生成演示文稿，可在生成前选择 HTML 网页版或原生 PPTX。

## 当前能力

- 输入源：PDF、DOCX、XLSX/XLSM、TXT/Markdown、HTML、网页 URL、直接粘贴文本
- 输出：本地可离线打开的 HTML deck；原生 PPTX（python-pptx）
- 生成前选择输出格式，并可选原生图表、演讲者备注、Edge TTS 旁白
- 6 套视觉主题：浅色办公、深色科技、咨询蓝、金色指数、极简黑白、活力渐变
- 页面角色版式：封面 / 章节 / 正文 / 图表 / 结尾自动映射到不同 HTML 样式和 PPTX 版式
- 可选用 OpenAI 兼容 API 做内容规划；未配置时使用本地启发式规划
- 可选使用本机 Office PowerPoint / WPS 演示导出每页 PNG，用于渲染校验
- 便携目录结构：复制整个 `PPTStudio` 文件夹到 U 盘/移动硬盘即可迁移

## 目录结构

```text
PPTStudio/
  start.bat                 # 双击启动
  requirements.txt
  app/                      # 主程序
    main.py
    window.py               # PySide6 界面
    pipeline.py             # 生成流程编排
    sources.py              # 文档转换
    planner.py              # LLM / 本地规划
    html_generator.py       # HTML deck
    pptx_generator.py       # PPTX deck
    qa.py / qa_worker.py    # Office/WPS 渲染预览
    audio.py                # Edge TTS 旁白
  data/
    config.json             # API Key 等本地配置
    templates/              # 可放 default.pptx 自定义模板
    logs/
  output/                   # 生成结果
  runtime/                  # 便携 Python（可选）
  tools/
    make_portable.bat       # 一键构建便携 Python 环境
    make_portable.ps1
```

## 本机快速运行

```powershell
python -m pip install -r requirements.txt
python app/main.py
```

## 便携部署（其他 Win10/Win11）

1. 把整个 `PPTStudio` 文件夹放到移动硬盘。
2. 在准备便携环境的电脑上运行 `tools\make_portable.bat`，会下载 Python embeddable 并安装依赖到 `runtime\python`。
3. 之后在任意 Win10/11 电脑上双击 `start.bat` 即可，无需目标机器安装 Python。

当前这份 `PPTStudio` 已经内置了 `runtime\python` 便携运行时，直接复制整个文件夹到其他 Win10/11 电脑即可使用。

目标机器需要至少一个演示软件用于 PPTX 渲染预览：Microsoft Office PowerPoint 或 WPS 演示。HTML 预览使用系统自带 Edge。

## 使用说明

1. 填写项目名称。
2. 添加 PDF/Word/Excel 文件、网页地址，或直接粘贴文本。
3. 选择输出格式：HTML 网页版或 PPTX 原生版。
4. 选择主题，按需勾选原生图表、演讲者备注、生成旁白、Office/WPS 渲染预览。
5. 如需 LLM 规划，在界面中启用并填写 Base URL、API Key、模型；配置会保存到 `data/config.json`。
6. 点击“生成”，完成后可在输出目录查看 `index.html`、`.pptx`、`preview/*.png` 和 `report.json`。

## 已知限制 / 下一步

- PPTX 母版/版式当前使用 python-pptx 默认模板；把自定义母版文件命名为 `data/templates/default.pptx` 后会自动使用它。
- 旁白当前生成独立 MP3 文件，尚未嵌入 PPTX 音轨，嵌入逻辑后续补。
- Edge TTS 依赖微软语音服务；当前网络或区域不可用时，旁白步骤会失败，可改为后续接入其他 TTS API。
- `.doc`、`.xls`、`.ppt` 老格式建议先用 WPS/Office 另存为新格式。
- LLM 规划失败会自动回退到本地启发式规划。
- Office/WPS COM 渲染在极少数机器上可能超时，可在 `data/config.json` 的 `qa.timeout_seconds` 调大。

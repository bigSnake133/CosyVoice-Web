# CosyVoice-Web

CosyVoice-Web 是一个面向短视频口播、批量文案配音和内容创作者的本地 Web 工具。它基于阿里云百炼 DashScope 的 CosyVoice 语音合成 API 创建，可以在浏览器里填写多条文案，选择已复刻的音色，一次生成多段本地 MP3。

这个项目不是 CosyVoice 模型部署工具，也不需要本地 GPU。它的目标是把 DashScope API 包装成一个轻量、可本地运行、适合批量工作的语音合成台。

![CosyVoice-Web 首页截图](assets/homepage.png)

## 适合做什么

- 批量把短视频文案转成口播 MP3。
- 管理多个 CosyVoice 复刻音色，用别名选择音色。
- 给同一组文案统一命名，例如 `topic_001.mp3`、`topic_002.mp3`。
- 一次生成多条音频，并打包下载 zip。
- 删除任务时可选择是否同步清理本地 `outputs/` 目录里的 MP3。

## 当前支持的语音大模型

当前版本主要支持阿里云百炼 DashScope CosyVoice TTS 模型：

- `cosyvoice-v3.5-plus`
- `cosyvoice-v3.5-flash`
- `cosyvoice-v3-plus`
- `cosyvoice-v3-flash`
- `cosyvoice-v2`
- `cosyvoice-v1`
- `auto`：根据复刻音色 ID 自动推断模型，推荐使用

说明：复刻音色通常和创建它时的目标模型绑定。若模型和音色不匹配，DashScope API 可能返回参数错误。页面里的 `自动匹配音色` 会优先根据音色 ID 前缀推断模型。

## 功能特性

- 原生 HTML/CSS/JavaScript 前端，无 React、Next.js 或前端构建步骤。
- Python 标准库本地 Web 服务，无需 Flask/FastAPI。
- ChatGPT 风格轻量 UI，浅灰背景、白色圆角卡片、轻阴影。
- 支持批量任务，默认 5 条文案输入。
- 支持单条添加、删除、批量删除。
- 支持批量生成 MP3。
- 支持生成结果在线播放、单条下载、复制本地路径。
- 支持批量下载 zip。
- 支持多个音色配置：保存音色别名和 voice id，主界面通过别名选择。
- 支持音量、语速、音调调节。
- 支持页面自动保存上次填写的模型、音色、文件名和文案。
- API Key 默认不保存，只有勾选 `记住 API Key` 时才保存到浏览器 localStorage。

## 本地安装准备

你需要准备：

- Python 3.10 或更高版本，推荐 Python 3.11。
- 阿里云百炼 Model Studio / DashScope API Key。
- 已在百炼完成复刻或可用的 CosyVoice 音色 ID。
- 可以访问 DashScope API 的网络环境。

DashScope API Key 通常是 `sk-...` 格式。不要填写阿里云 AccessKey ID 或 AccessKey Secret。

## 安装步骤

克隆项目：

```bash
git clone https://github.com/bigSnake133/CosyVoice-Web.git
cd CosyVoice-Web
```

创建虚拟环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

启动本地服务：

```bash
python3 -B tts_web_server.py
```

打开浏览器：

```text
http://127.0.0.1:8765
```

## 使用流程

1. 打开 `http://127.0.0.1:8765`。
2. 填写 DashScope API Key。
3. 点击音色下拉框旁边的齿轮，配置音色别名和 voice id。
4. 模型建议选择 `自动匹配音色`。
5. 填写一条或多条文案。
6. 在 `统一音频名称` 里填写基础名称。
7. 点击 `应用编号命名`，自动生成 `名称_001.mp3`、`名称_002.mp3`。
8. 点击 `批量生成语音`。
9. 生成后可以在线播放、单条下载、复制路径，或点击 `批量下载` 下载 zip。
10. 下一批开始前，可以点击 `批量删除`。弹框中可选择是否同步删除本地 MP3。

## 文件结构

```text
.
├── index.html                         # 本地 Web 前端
├── tts_web_server.py                  # Python 本地 Web 服务和 DashScope 调用
├── cosyvoice_tts.py                   # 命令行备用脚本
├── test_tts_web_server.py             # 单元测试
├── requirements.txt                   # Python 依赖
├── assets/
│   └── homepage.png                   # README 首页截图
├── outputs/                           # 运行时生成的 MP3，默认不提交
└── CosyVoice本地Web程序复刻说明.md       # 更详细的复刻说明
```

## 命令行备用脚本

如果不想打开网页，也可以直接使用命令行脚本：

```bash
export DASHSCOPE_API_KEY="sk-..."
python3 cosyvoice_tts.py \
  --voice "cosyvoice-v3.5-plus-bailian-xxxx" \
  --text "这里填写要合成的文案" \
  --output "demo.mp3"
```

## 常见问题

### 报错 Unauthorized, your api-key is invalid

检查是否填的是百炼 DashScope API Key，而不是阿里云 AccessKey ID/Secret。也可以点击页面里的 `清空已保存 Key`，重新粘贴真实 Key。

### 报错 InvalidParameter 或模型引擎错误

通常是模型和音色不匹配。优先选择 `自动匹配音色`，或确认该 voice id 创建时绑定的目标模型。

### 生成的音频在哪里

默认保存在项目目录下的：

```text
outputs/
```

该目录已加入 `.gitignore`，不会上传到 GitHub。

## 开源协议

本项目使用 MIT License。请遵守阿里云百炼 DashScope 和 CosyVoice 相关服务条款，确保你有权使用所配置的音色和生成内容。

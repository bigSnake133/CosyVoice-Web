# CosyVoice 本地 Web 程序复刻说明

## 目标

制作一个运行在本机的语音合成 Web 小程序，让用户不用每次在终端输入 Python 命令，也不用反复填写参数。用户打开浏览器页面后，可以填写 DashScope API Key、克隆音色 ID、合成文案和输出文件名，点击按钮后生成 MP3，并在页面内直接播放和下载。

这个程序用于调用阿里云百炼 DashScope 的 CosyVoice 语音合成能力，尤其适合已经在百炼完成音色复刻、拿到 `voice id` 后，批量把文案转成口播音频。

## 最终文件结构

推荐把所有文件放在同一个目录，例如：

```text
CosyVoice-Web
├── index.html
├── tts_web_server.py
├── cosyvoice_tts.py
├── outputs/
└── CosyVoice本地Web程序复刻说明.md
```

各文件职责：

- `index.html`：浏览器操作界面，负责收集参数、维护多条批量任务、保存上次填写内容、请求本地 Python 服务、播放和下载生成结果。
- `tts_web_server.py`：本地 Web 服务，监听 `127.0.0.1:8765`，提供页面，并调用 DashScope CosyVoice 生成音频。
- `cosyvoice_tts.py`：命令行备用脚本，可以不打开网页，直接用 Python 参数生成 MP3。
- `outputs/`：生成的 MP3 保存目录。

## 技术架构

整体链路：

```text
浏览器 index.html
  ↓ fetch POST /api/synthesize-batch
本地 Python 服务 tts_web_server.py
  ↓ DashScope SDK
阿里云百炼 CosyVoice
  ↓ MP3 bytes
本地 outputs/*.mp3
  ↓
网页播放 / 下载
```

这个程序不是纯静态网页。`index.html` 只是前端界面，真正调用 DashScope、保存文件、处理 API Key 的逻辑在 Python 服务端。

## 依赖安装

需要 Python 3.11 或相近版本，并安装 DashScope SDK：

```bash
python3 -m pip install dashscope
```

macOS 上如果出现 SSL 证书错误，可以运行 Python 官方证书安装脚本：

```bash
/Applications/Python\ 3.11/Install\ Certificates.command
```

如果 Python 版本不同，把 `Python 3.11` 换成实际版本目录。

## 启动方式

进入目录：

```bash
cd CosyVoice-Web
```

启动本地 Web 服务：

```bash
python3 -B tts_web_server.py
```

浏览器打开：

```text
http://127.0.0.1:8765
```

`-B` 的作用是禁止 Python 生成 `__pycache__`，在某些目录权限较敏感的环境里更稳。

## 页面功能要求

页面至少包含以下输入项：

- DashScope API Key
- 克隆音色 ID，也就是 `voice id`
- 模型选择，默认推荐 `自动匹配音色`
- 多条批量任务，每条任务包含输出文件名和合成文案

页面至少包含以下按钮：

- `生成语音`
- `恢复示例`
- `清空已保存 Key`
- 生成成功后显示 `下载 MP3`
- 生成成功后支持 `批量下载`，一次打包下载本批次成功生成的 MP3，避免逐条点击。
- 生成成功后支持页面内 audio 播放
- 生成成功后支持复制本地文件路径
- 支持添加一条任务
- 支持删除单条任务；点击删除时先弹框确认，弹框列出这条任务本次生成的本地 MP3 文件名和绝对路径。
- 支持清空空白任务
- 支持批量删除：点击时先弹框确认，列出本批次生成文件；确认后删除当前所有任务行，只保留第一条空任务，并按当前统一音频名称重命名为 `名称_001.mp3`，方便下一批重新开始。
- 删除单条或批量删除时，弹框里提供 `同时删除 outputs 目录下对应的本地 MP3 文件` 复选框；只有勾选后才真正删除本地文件，不勾选时只调整页面任务列表。
- 支持统一音频名称前缀：用户只填一次基础名称，点击“应用编号命名”后，自动生成 `名称_001.mp3`、`名称_002.mp3`、`名称_003.mp3`。
- 支持全局声音调节：音量 `volume`、语速 `speechRate`、音调 `pitchRate`，并保存上次设置。
- 支持音色配置：用户点击齿轮维护多个音色，每个音色包含别名和 voice id；主页面只通过别名下拉选择。
- `应用编号命名`、`批量下载`、`批量删除` 三个按钮放在统一音频名称输入框后面，作为同一组批量操作。

## UI 风格要求

当前版本不引入 React、Next.js 或 Tailwind 构建链，仍然使用单文件 `index.html` 的原生 HTML/CSS/JavaScript。UI 目标是接近 ChatGPT 的轻量工作台风格：

- 页面背景使用浅灰色 `#f7f7f8`。
- 内容区域使用白色卡片，圆角约 `16px`，轻阴影 `shadow-sm` 级别。
- 页面间距保持克制，主要使用 `16px`、`24px`、`gap: 12px/16px`。
- 按钮简洁、圆角、轻 hover 过渡；主按钮使用绿色强调，次级按钮使用白底细边框。
- 输入框、选择框、文案框使用白底、细边框、圆角和柔和聚焦态，接近 ChatGPT 对话输入框的干净感。
- 任务行仍然保持横向工作台布局：文案、音频名称、输出结果、操作列；移动端自动纵向堆叠，避免横向溢出。
- 声音调节、说明区继续保持折叠，减少首屏占用。

页面保存规则：

- 使用浏览器 `localStorage` 保存上次填写的 voice id、模型、每条任务的输出文件名和文案。
- API Key 默认不要保存。
- 只有用户勾选“记住 API Key”时，才把 API Key 保存在浏览器本地。
- 提供“清空已保存 Key”按钮，防止浏览器一直使用旧 Key 或测试 Key。

## 服务端接口要求

本地服务使用 Python 标准库即可，不需要 Flask/FastAPI。可以使用：

```python
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
```

推荐接口：

```text
POST /api/synthesize
```

批量生成推荐接口：

```text
POST /api/synthesize-batch
```

批量下载推荐接口：

```text
POST /api/download-batch
```

删除本地文件推荐接口：

```text
POST /api/delete-files
```

请求 JSON：

```json
{
  "apiKey": "sk-...",
  "voice": "cosyvoice-v3.5-plus-bailian-xxxx",
  "model": "auto",
  "text": "要合成的文案",
  "outputName": "cosyvoice_demo.mp3"
}
```

批量请求 JSON：

```json
{
  "apiKey": "sk-...",
  "voice": "cosyvoice-v3.5-plus-bailian-xxxx",
  "model": "auto",
  "items": [
    {
      "outputName": "001.mp3",
      "text": "第一条文案"
    },
    {
      "outputName": "002.mp3",
      "text": "第二条文案"
    }
  ]
}
```

成功响应：

```json
{
  "ok": true,
  "fileName": "cosyvoice_demo.mp3",
  "audioUrl": "/outputs/cosyvoice_demo.mp3",
  "absolutePath": "/path/to/CosyVoice-Web/outputs/cosyvoice_demo.mp3",
  "model": "cosyvoice-v3.5-plus"
}
```

批量成功响应：

```json
{
  "ok": true,
  "results": [
    {
      "ok": true,
      "index": 0,
      "fileName": "001.mp3",
      "audioUrl": "/outputs/001.mp3",
      "absolutePath": "/path/to/CosyVoice-Web/outputs/001.mp3",
      "model": "cosyvoice-v3.5-plus"
    },
    {
      "ok": false,
      "index": 1,
      "fileName": "002.mp3",
      "error": "单条失败原因",
      "model": "cosyvoice-v3.5-plus"
    }
  ],
  "model": "cosyvoice-v3.5-plus"
}
```

批量下载请求 JSON：

```json
{
  "files": [
    "cosyvoice_demo_001.mp3",
    "cosyvoice_demo_002.mp3"
  ]
}
```

批量下载响应：

```text
Content-Type: application/zip
Content-Disposition: attachment; filename="cosyvoice_batch.zip"
```

服务端只会从当前目录的 `outputs/` 文件夹里读取已经生成的 MP3，并会过滤不存在或不安全的文件名，避免通过接口读取其他本地文件。

删除本地文件请求 JSON：

```json
{
  "files": [
    "cosyvoice_demo_001.mp3",
    "cosyvoice_demo_002.mp3"
  ]
}
```

删除本地文件成功响应：

```json
{
  "ok": true,
  "deleted": [
    {
      "fileName": "cosyvoice_demo_001.mp3",
      "absolutePath": "/path/to/CosyVoice-Web/outputs/cosyvoice_demo_001.mp3"
    }
  ]
}
```

服务端删除文件时必须复用安全文件名过滤逻辑，只允许删除 `outputs/` 目录下真实存在的 MP3，不能删除任意本地路径。

失败响应：

```json
{
  "ok": false,
  "error": "可读的错误信息"
}
```

## 关键参数说明

### API Key

必须是阿里云百炼 Model Studio / DashScope 的 API Key，通常是 `sk-...` 格式。

注意不要填成：

- 阿里云 AccessKey ID
- 阿里云 AccessKey Secret
- 旧的测试 Key
- 复制时带了中文引号或英文引号的字符串

服务端应清理 API Key 两侧的空格和引号：

```python
def normalize_secret(value: str) -> str:
    return value.strip().strip("\"'“”‘’").strip()
```

### voice

`voice` 是百炼音色复刻完成后返回的音色 ID，例如：

```text
cosyvoice-v3.5-plus-bailian-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

这个 ID 不能随便改，也不能跨账号使用。API Key 所属账号需要有权使用这个 voice id。

### model

推荐默认使用：

```text
auto
```

原因是 CosyVoice 的音色和模型必须匹配。比如 `cosyvoice-v3.5-plus-bailian-...` 通常需要用 `cosyvoice-v3.5-plus`。如果错误地使用 `cosyvoice-v1`，可能报：

```text
InvalidParameter
[tts]Engine return error code: 418
```

推荐服务端根据 voice id 自动推断模型：

```python
def infer_model(voice: str, requested_model: str) -> str:
    model = requested_model.strip()
    if model and model.lower() != "auto":
        if model == "cosyvoice-v1" and voice.startswith("cosyvoice-"):
            return infer_model(voice, "auto")
        return model

    known_prefixes = (
        "cosyvoice-v3.5-plus",
        "cosyvoice-v3.5-flash",
        "cosyvoice-v3-plus",
        "cosyvoice-v3-flash",
        "cosyvoice-v2",
    )
    for prefix in known_prefixes:
        if voice.startswith(prefix):
            return prefix

    if voice.endswith("_v3"):
        return "cosyvoice-v3-flash"
    if voice.endswith("_v2"):
        return "cosyvoice-v2"
    return "cosyvoice-v3.5-plus"
```

### 音频格式

推荐生成 MP3：

```python
AudioFormat.MP3_24000HZ_MONO_256KBPS
```

输出文件名要做安全清理，防止特殊字符造成路径问题，并确保以 `.mp3` 结尾。

### 声音调节

页面提供三个全局滑块，批量生成时每条语音共用同一组参数：

```text
volume: 0-100，默认 70
speechRate: 0.5-2.0，默认 1.0
pitchRate: 0.5-2.0，默认 1.0
```

推荐服务端做范围保护：

```python
volume = clamp_int(payload.get("volume"), 0, 100, 70)
speech_rate = clamp_float(payload.get("speechRate"), 0.5, 2.0, 1.0)
pitch_rate = clamp_float(payload.get("pitchRate"), 0.5, 2.0, 1.0)
```

调用 `SpeechSynthesizer` 时传入：

```python
synthesizer = SpeechSynthesizer(
    model=model,
    voice=voice,
    format=AudioFormat.MP3_24000HZ_MONO_256KBPS,
    volume=volume,
    speech_rate=speech_rate,
    pitch_rate=pitch_rate,
)
```

## 正确的 DashScope SDK 调用方式

重点：不要使用旧入口：

```python
from dashscope import SpeechSynthesizer
```

旧入口在 CosyVoice v2/v3/v3.5 音色上可能只返回时间戳片段，例如 `begin_time`、`end_time`，而不是稳定返回 MP3 音频二进制。

推荐使用新版入口：

```python
import dashscope
from dashscope.audio.tts_v2 import AudioFormat, SpeechSynthesizer

dashscope.api_key = api_key

synthesizer = SpeechSynthesizer(
    model=model,
    voice=voice,
    format=AudioFormat.MP3_24000HZ_MONO_256KBPS,
)
audio_data = synthesizer.call(text)
```

如果 `audio_data` 有值，就直接写入文件：

```python
output_path.write_bytes(audio_data)
```

## 必须显式设置 dashscope.api_key

只设置环境变量不够稳：

```python
os.environ["DASHSCOPE_API_KEY"] = api_key
```

还要显式设置：

```python
dashscope.api_key = api_key
```

否则可能报：

```text
No api key provided.
```

## 踩坑记录

### 1. 只设置环境变量导致 SDK 读不到 Key

现象：

```text
No api key provided. You can set by dashscope.api_key = your_api_key...
```

解决：

```python
os.environ["DASHSCOPE_API_KEY"] = api_key
dashscope.api_key = api_key
```

### 2. API Key 类型错误

现象：

```text
401 Unauthorized, your api-key is invalid!
```

原因通常是：

- 填了 AccessKey ID / AccessKey Secret
- 填了过期或错误的 DashScope Key
- 浏览器 localStorage 保存了旧 Key
- 复制时多带了引号或不可见空白

解决：

- 页面增加“清空已保存 Key”
- 服务端清理 Key 两侧空白和引号
- 401 时显示遮罩后的 Key 片段和长度，帮助判断是否填错

### 3. 模型和音色不匹配

现象：

```text
InvalidParameter
[tts]Engine return error code: 418
```

原因：

`voice id` 是某个 CosyVoice 模型创建的，但请求时用了不匹配的模型。例如音色是 `cosyvoice-v3.5-plus-bailian-...`，却使用 `cosyvoice-v1`。

解决：

- 页面模型默认设置为 `自动匹配音色`
- 服务端根据 voice id 自动推断 model

### 4. 只返回 begin_time

现象：

页面或返回内容里只看到：

```text
begin_time
```

原因：

使用了旧 SDK 入口 `from dashscope import SpeechSynthesizer`，拿到了时间戳信息，而不是 MP3 音频二进制。

解决：

改用：

```python
from dashscope.audio.tts_v2 import AudioFormat, SpeechSynthesizer
```

并通过：

```python
audio_data = synthesizer.call(text)
```

获取音频 bytes。

### 5. macOS Python SSL 证书问题

现象：

```text
SSLCertVerificationError
certificate verify failed
```

解决：

运行 Python 官方证书安装脚本：

```bash
/Applications/Python\ 3.11/Install\ Certificates.command
```

### 6. 本地服务不要暴露整个目录

本地服务只应该开放：

- `/`
- `/index.html`
- `/outputs/...`
- `/api/synthesize`

不要把同目录下的 Python 脚本直接暴露给浏览器访问。服务端 `translate_path` 要限制路径。

## 错误提示设计

错误信息要给用户可执行的下一步，而不是只返回原始异常。

例如 401 时：

```text
生成失败：API Key 鉴权失败。当前传入 Key=sk-xxx...xxxx，长度=xx。
请确认它是阿里云百炼 Model Studio 的 DashScope API Key，不是 AccessKey ID/Secret，也不是旧的测试 Key。
本次使用 model=...，voice=...
```

不要完整打印 API Key。

## 前端体验要求

界面应简单直接，适合每天重复使用：

- 第一屏就展示完整操作表单，不做营销落地页。
- 按钮文案明确：批量生成语音、添加一条、清空空白项、恢复示例、清空已保存 Key、下载 MP3、复制本地路径。
- 生成中禁用按钮，显示“正在生成语音，请稍等...”。
- 成功后按条显示本地保存路径、播放器和下载按钮。
- 失败后在对应条目中显示完整可读错误。
- 每条文案输入框要足够大，适合粘贴长文案。
- 页面刷新后保留上次填写内容。
- 顶部说明区域必须紧凑，避免占用首屏；说明文字放入可折叠的 `details/summary` 中，默认只显示“说明”入口。
- 标题、状态栏、API Key、voice id、model 设置区都要压缩高度，让用户打开页面后尽快看到文案输入区。
- 全局设置区使用横向三列：API Key、克隆音色 ID、模型。
- 在设置区下方提供紧凑的声音调节滑块：音量、语速、音调。
- 声音调节默认折叠成摘要，例如 `音量 70 · 语速 1.00 · 音调 1.00`，避免占用首屏空间。
- 声音调节展开后必须竖向排列，每个滑块独占一行，并限制在当前设置卡片宽度内，避免横向溢出屏幕。
- 批量任务默认显示 5 条，而不是 1 条或 2 条。
- 任务行横向排列，顺序固定为：文案输入框在最前，音频名称第二，输出结果第三，删除按钮最后。
- 每条任务的操作列固定在最右侧，包含删除按钮；生成成功后，下载 MP3 和复制本地路径按钮也显示在这一列。
- 每条任务的文案框保持紧凑但可编辑，默认高度约 76px，用户需要长文案时可手动拖拽扩展。
- 在任务列表上方提供“统一音频名称”输入框和“应用编号命名”按钮。输入 `cosyvoice_demo` 后，当前所有任务应被批量命名为 `cosyvoice_demo_001.mp3`、`cosyvoice_demo_002.mp3` 等。
- 保留每条任务的单独音频名称输入框，方便用户在自动编号后手动微调个别文件名。

## 安全要求

- API Key 默认不保存。
- 如果保存 Key，只保存在用户本机浏览器 `localStorage`。
- 错误信息中只能显示 Key 的遮罩片段，不要打印完整 Key。
- 本地服务监听 `127.0.0.1`，不要默认监听 `0.0.0.0`。
- 生成文件只写入当前目录下的 `outputs/`。
- 输出文件名要清理特殊字符。

## 给其他 AI 的复刻提示词

可以把下面这段直接交给其他 AI：

```text
请帮我写一个本地运行的 CosyVoice 语音合成 Web 小程序，要求如下：

1. 使用 Python 3 和阿里云 DashScope SDK。
2. 不使用 Flask/FastAPI，优先用 Python 标准库 http.server 实现本地服务。
3. 本地服务监听 127.0.0.1:8765。
4. 同目录下创建 index.html、tts_web_server.py、cosyvoice_tts.py。
5. index.html 是操作页面，包含：
   - DashScope API Key 输入框
   - 克隆音色别名下拉框
   - 音色配置齿轮按钮，弹窗中维护别名和 voice id
   - model 下拉框，默认“自动匹配音色”
   - 多条批量任务，每条任务包含输出文件名输入框和文案 textarea
   - 默认 5 条任务
   - 紧凑顶部说明，说明内容默认折叠
   - 音量、语速、音调三个滑块，默认折叠成摘要；展开后竖向排列，保存上次设置
   - 横向任务行布局，顺序为：文案、音频名称、输出结果、删除
   - 统一音频名称输入框
   - 应用编号命名按钮，按 `名称_001.mp3`、`名称_002.mp3` 自动改写当前任务文件名
   - 批量生成语音按钮
   - 添加一条按钮
   - 删除单条任务按钮
   - 清空空白项按钮
   - 恢复示例按钮
   - 清空已保存 Key 按钮
   - 每条成功结果都有 audio 播放器
   - 每条成功结果都有下载 MP3 按钮
   - 每条成功结果都有复制本地路径按钮
6. 页面用 localStorage 保存上次填写的 voice、model、tasks。tasks 数组中每条包含 outputName 和 text。
7. API Key 默认不保存，只有用户勾选“记住 API Key”时才保存。
8. tts_web_server.py 提供：
   - GET / 返回 index.html
   - POST /api/synthesize 调用 DashScope
   - POST /api/synthesize-batch 批量调用 DashScope，按顺序逐条生成
   - /outputs/... 提供生成后的 mp3 文件
9. 服务端必须限制静态文件访问，不要暴露同目录下的 Python 脚本。
10. 使用新版 SDK：
    from dashscope.audio.tts_v2 import AudioFormat, SpeechSynthesizer
    不要使用旧的 from dashscope import SpeechSynthesizer。
11. 调用前必须同时设置：
    os.environ["DASHSCOPE_API_KEY"] = api_key
    dashscope.api_key = api_key
12. 使用：
    AudioFormat.MP3_24000HZ_MONO_256KBPS
13. model 默认 auto，并根据 voice id 推断：
    - voice 以 cosyvoice-v3.5-plus 开头，则 model=cosyvoice-v3.5-plus
    - voice 以 cosyvoice-v3.5-flash 开头，则 model=cosyvoice-v3.5-flash
    - voice 以 cosyvoice-v3-plus 开头，则 model=cosyvoice-v3-plus
    - voice 以 cosyvoice-v3-flash 开头，则 model=cosyvoice-v3-flash
    - voice 以 cosyvoice-v2 开头，则 model=cosyvoice-v2
    - voice 以 _v3 结尾，则 model=cosyvoice-v3-flash
    - voice 以 _v2 结尾，则 model=cosyvoice-v2
    - 否则默认 cosyvoice-v3.5-plus
14. 如果用户误选 cosyvoice-v1，但 voice 以 cosyvoice- 开头，服务端仍自动改成 auto 推断。
15. API Key 要清理首尾空格和中英文引号。
16. 401 错误时给出友好提示，显示遮罩 Key 和长度，但不要打印完整 Key。
17. 输出文件保存到同目录 outputs 文件夹。
18. 输出文件名要清理非法字符，并确保以 .mp3 结尾。
19. cosyvoice_tts.py 是命令行备用脚本，支持 --api-key、--voice、--model、--text、--output 参数。
20. 请同时给出运行命令：
    python3 -m pip install dashscope
    python3 -B tts_web_server.py
    http://127.0.0.1:8765

请生成完整可运行代码，并解释常见错误：
- No api key provided：需要设置 dashscope.api_key
- 401 Unauthorized：API Key 类型或内容错误
- InvalidParameter / Engine return error code 418：model 和 voice 不匹配
- 只返回 begin_time：使用了旧 SDK，应该改用 dashscope.audio.tts_v2
- SSL certificate verify failed：macOS Python 需要运行 Install Certificates.command
```

## 验收标准

满足以下条件才算完成：

- `python3 -m pip install dashscope` 可安装依赖。
- `python3 -B tts_web_server.py` 能启动本地服务。
- 浏览器打开 `http://127.0.0.1:8765` 能看到页面。
- 页面刷新后仍保留上次填写的多条文案、voice id、model、每条输出文件名。
- 填入真实 DashScope API Key 和有效 voice id 后，点击批量生成能一次得到多条 MP3。
- MP3 全部保存到 `outputs/`。
- 页面能按条播放和下载 MP3。
- 命令行脚本 `cosyvoice_tts.py` 也能生成 MP3。
- 错误提示能指导用户修正 Key、模型、voice 或证书问题。

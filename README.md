# 智能菜谱小程序（YOLOv8 + 多模态输入）

基于 **微信小程序 + Python Flask** 的 AI 食谱应用。用户可通过 **拍照 / 文字 / 语音** 三种方式录入食材，
系统识别后生成结构化菜谱或采购清单。核心特色是三通道输入共用同一套菜谱生成逻辑。

## 功能

| 通道 | 说明 |
|------|------|
| 图片 | YOLOv8 目标检测，返回食材名称、置信度、检测框，支持手动修正 |
| 文字 | 手动输入 / 批量拆分 / 快捷标签 / 忌口筛选 |
| 语音 | 录音 + 声波动效，对接腾讯云 ASR 转文字后解析食材 |

统一输出：菜名、所需材料、制作步骤、注意事项，并附带总热量。

## 技术栈

- 前端：微信小程序原生框架（WXML / WXSS / JS）
- 后端：Python + Flask
- 检测：YOLOv8 / YOLOv11
- 语音：腾讯云 ASR
- 生成：大语言模型 API（通义千问 / DeepSeek / OpenAI 可切换），失败时回退规则模板

## 目录结构

```
backend/         Flask 后端
  detection/     YOLO 检测模块
  generation/    菜谱生成模块（Prompt 模板）
  asr/           语音识别模块
  text_processing/ 文本清洗与拆分
  config/        配置（.env 读取）
  logging_config/ 日志
miniprogram/     微信小程序
  pages/         index / detect / text-input / voice-input / result
paper_assets/    论文插图
paper_build/     论文构建脚本
```

## 快速开始

### 后端

```bash
pip install -r backend/requirements.txt
copy backend\.env.example backend\.env   # 填入模型路径与 API Key
python backend/app.py                    # 默认监听 0.0.0.0:5000
```

用 `ipconfig` 查看局域网 IP，小程序接口地址配置为该 IP + 5000 端口。

### 前端

用微信开发者工具打开 `miniprogram/` 目录，手机与电脑接入同一 WiFi 即可联调。

## 配置说明

所有密钥通过 `backend/.env` 提供，**不要写入代码或提交到仓库**。
参考 `backend/.env.example`，需配置：

- `YOLO_MODEL_PATH`：模型权重路径（`.pt` 已加入 .gitignore）
- `LLM_API_KEY` / `LLM_API_URL` / `LLM_MODEL_NAME`
- `TENCENT_ASR_SECRET_ID` / `TENCENT_ASR_SECRET_KEY` / `TENCENT_ASR_REGION`

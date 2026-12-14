# -*- coding: utf-8 -*-
"""
语音识别诊断脚本
用于排查语音识别返回空结果的问题
直接调用 VoiceRecognizer（基于腾讯云官方 SDK），隔离验证后端 ASR 链路。
"""

import os
from asr.voice_recognizer import VoiceRecognizer
from config.settings import Config

print("=" * 60)
print("AI食谱小程序 - 语音识别诊断")
print("=" * 60)

# 检查配置
print("\n【配置检查】")
print(f"SecretId: {Config.TENCENT_ASR_SECRET_ID[:10]}...{Config.TENCENT_ASR_SECRET_ID[-10:]}")
print(f"SecretKey: {'*' * len(Config.TENCENT_ASR_SECRET_KEY)}")
print(f"Region: {Config.TENCENT_ASR_REGION}")

if not Config.TENCENT_ASR_SECRET_ID or not Config.TENCENT_ASR_SECRET_KEY:
    print("\n❌ 错误：腾讯云 ASR 密钥未配置！")
    exit(1)

print("\n✅ 配置正常")

# 查找测试音频文件
upload_dir = "uploads"
if not os.path.exists(upload_dir):
    print(f"\n❌ uploads 目录不存在")
    exit(1)

audio_files = [f for f in os.listdir(upload_dir) if f.lower().endswith(('.wav', '.mp3', '.pcm'))]

if not audio_files:
    print(f"\n⚠️  uploads 目录中没有音频文件")
    print("\n💡 提示:")
    print("1. 在小程序中使用语音识别功能录制一段语音")
    print("2. 查看 Flask 控制台 / app.log，确认音频已上传")
    print("3. 将音频文件复制到 backend/uploads/ 目录")
    print("4. 重新运行此脚本")
    exit(1)

print(f"\n找到 {len(audio_files)} 个音频文件:\n")
for i, audio in enumerate(audio_files, 1):
    filepath = os.path.join(upload_dir, audio)
    size = os.path.getsize(filepath)
    print(f"  {i}. {audio} ({size} 字节)")

# 选择第一个音频文件进行测试
test_audio = os.path.join(upload_dir, audio_files[0])
audio_format = test_audio.split('.')[-1].lower()
print(f"\n{'=' * 60}")
print(f"测试音频: {test_audio} ({audio_format})")
print("-" * 60)

try:
    with open(test_audio, 'rb') as f:
        audio_data = f.read()
    print(f"\n音频大小: {len(audio_data)} 字节")

    recognizer = VoiceRecognizer()
    print("\n开始语音识别（使用官方 SDK）...")

    result = recognizer.recognize(audio_data, audio_format, sample_rate=16000)

    print(f"\n识别结果:")
    if result:
        print(f"  ✅ 成功: '{result}'")
        print("\n🎉 后端 ASR 链路正常！若小程序仍识别不出，请检查:")
        print("   - 手机与电脑是否在同一 WiFi")
        print("   - app.js 的 baseUrl 是否为电脑当前局域网 IP")
        print("   - app.log 中 /api/voice_recognize 的请求是否到达")
    else:
        print(f"  ❌ 失败: 返回空字符串")
        print("\n请查看上方 ASR 日志中的错误码，常见原因:")
        print("   - AuthFailure.*: 密钥错误或签名失败（已改用官方 SDK，基本不会再出现）")
        print("   - ErrorInvalidVoicedata: 音频格式问题（已加 WAV 重封装）")
        print("   - LimitExceeded: 免费额度用尽")

except Exception as e:
    print(f"\n❌ 测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)

# -*- coding: utf-8 -*-
"""
语音识别模块
对接腾讯云 ASR 服务，将语音文件转换为文字
支持 PCM / WAV / MP3 等常见音频格式

实现说明：
- 使用腾讯云官方 SDK（tencentcloud-sdk-python-asr）调用 SentenceRecognition
  一句话识别接口，由 SDK 负责 TC3-HMAC-SHA256 签名，避免手写签名带来的
  鉴权失败问题。
- 微信小程序 RecorderManager 产出的 WAV 会附带 durationTime= 等非标准
  数据，腾讯云会报 ErrorInvalidVoicedata。这里在转发前用 Python 标准库
  wave 将 WAV 重封装成标准 16k/16bit/mono PCM-WAV，无需外部依赖。
"""

import io
import wave

from config.settings import Config
from logging_config.logger import get_logger

# 腾讯云 ASR 官方 SDK
from tencentcloud.common import credential
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.asr.v20190614 import asr_client, models

# 获取模块日志记录器
logger = get_logger('asr')


class VoiceRecognizer:
    """
    语音识别器
    封装腾讯云 ASR（自动语音识别）API 调用逻辑
    将语音文件转为文字后，交由文本处理模块解析食材信息
    """

    def recognize(self, audio_data: bytes, audio_format: str = 'wav',
                  sample_rate: int = 16000) -> str:
        """
        将语音数据转换为文字
        :param audio_data: 语音文件的二进制数据
        :param audio_format: 音频格式（wav/mp3/pcm）
        :param sample_rate: 采样率（默认 16000Hz）
        :return: 识别出的文字内容，失败返回空字符串
        """
        if not audio_data:
            logger.warning('语音数据为空')
            return ''

        # 检查腾讯云 ASR 配置
        if not Config.TENCENT_ASR_SECRET_ID or not Config.TENCENT_ASR_SECRET_KEY:
            logger.warning('腾讯云 ASR 密钥未配置，语音识别功能不可用')
            return ''

        # 微信 WAV 带非标准元数据，先重封装成标准 WAV
        fmt = (audio_format or 'wav').lower()
        if fmt == 'wav':
            audio_data = self._normalize_wav(audio_data)

        logger.info(f'开始语音识别，音频格式: {fmt}，大小: {len(audio_data)} 字节')

        try:
            result = self._call_asr_api(audio_data, fmt, sample_rate)
            if result:
                logger.info(f'语音识别成功，结果: {result}')
                return result
            logger.warning('语音识别返回空结果，可能原因：1.音频格式不匹配 2.音频质量差 3.说话声音太小')
            return ''
        except Exception as e:
            logger.error(f'语音识别异常: {str(e)}')
            import traceback
            logger.error(traceback.format_exc())
            return ''

    @staticmethod
    def _normalize_wav(audio_data: bytes) -> bytes:
        """
        将微信录音的 WAV 重封装成标准 WAV
        微信 RecorderManager 产出的 WAV 会在标准 RIFF 数据后追加
        durationTime= 之类的非标准内容，导致腾讯云解码失败。
        这里用 wave 模块只读取有效的 PCM 帧，再写成纯净的标准 WAV。
        解析失败时回退原始数据，不阻断流程。
        """
        try:
            with wave.open(io.BytesIO(audio_data), 'rb') as wf:
                nchannels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                framerate = wf.getframerate()
                nframes = wf.getnframes()
                frames = wf.readframes(nframes)

            buf = io.BytesIO()
            with wave.open(buf, 'wb') as out:
                out.setnchannels(nchannels)
                out.setsampwidth(sampwidth)
                out.setframerate(framerate)
                out.writeframes(frames)
            normalized = buf.getvalue()

            logger.info(f'WAV 重封装完成: {nchannels}ch/{sampwidth*8}bit/{framerate}Hz, '
                        f'{len(audio_data)} -> {len(normalized)} 字节')
            return normalized
        except Exception as e:
            # 不是标准 WAV 或无法解析，原样返回交给腾讯云处理
            logger.warning(f'WAV 重封装失败，使用原始数据: {str(e)}')
            return audio_data

    def _call_asr_api(self, audio_data: bytes, audio_format: str,
                      sample_rate: int) -> str:
        """
        通过腾讯云官方 SDK 调用一句话识别接口
        :param audio_data: 原始音频二进制数据
        :param audio_format: 音频格式（wav/mp3/pcm 等）
        :param sample_rate: 采样率
        :return: 识别结果文本，识别失败返回空字符串
        """
        import base64

        cred = credential.Credential(
            Config.TENCENT_ASR_SECRET_ID,
            Config.TENCENT_ASR_SECRET_KEY
        )

        http_profile = HttpProfile(endpoint='asr.tencentcloudapi.com')
        client_profile = ClientProfile()
        client_profile.httpProfile = http_profile

        client = asr_client.AsrClient(
            cred, Config.TENCENT_ASR_REGION, client_profile
        )

        audio_base64 = base64.b64encode(audio_data).decode('utf-8')

        req = models.SentenceRecognitionRequest()
        req.ProjectId = 0
        req.SubServiceType = 2
        req.EngSerViceType = '16k_zh'          # 中文普通话引擎
        req.SourceType = 1                      # 1 = 音频数据放在 Data 字段
        req.VoiceFormat = audio_format          # wav / mp3 / pcm ...
        req.UsrAudioKey = 'ai-recipe'
        req.Data = audio_base64
        req.DataLen = len(audio_data)           # 原始音频字节数，非 base64 长度

        logger.info(f'调用腾讯云 ASR，VoiceFormat={req.VoiceFormat}, '
                    f'DataLen={req.DataLen} 字节, base64 长度={len(audio_base64)} 字符')

        resp = client.SentenceRecognition(req)

        # SDK 已将响应解包到对象层级，Result 即识别文本
        text = getattr(resp, 'Result', '') or ''
        return text

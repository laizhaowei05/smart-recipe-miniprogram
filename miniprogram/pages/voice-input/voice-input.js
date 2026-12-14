/**
 * 语音输入页面 - voice-input.js
 * 负责录音控制、语音识别调用、结果展示和手动修正
 * 使用微信 RecorderManager API 进行录音
 */

const api = require('../../utils/api');
const app = getApp();

// 获取全局录音管理器实例
const recorderManager = wx.getRecorderManager();

Page({
  data: {
    // 是否正在录音
    isRecording: false,
    // 是否有麦克风权限
    hasPermission: true,
    // 录音时长（秒）
    recordTime: 0,
    // 识别出的文字
    recognizedText: '',
    // 解析出的食材列表
    parsedIngredients: [],
    // 是否已完成识别
    recognizeDone: false
  },

  // 录音计时器
  _timer: null,
  // 录音秒数
  _seconds: 0,

  /**
   * 页面加载时初始化录音事件监听
   */
  onLoad() {
    this._initRecorderEvents();
  },

  /**
   * 页面卸载时清理计时器
   */
  onUnload() {
    this._clearTimer();
  },

  /**
   * 初始化录音管理器事件回调
   * 监听录音开始、结束、错误等事件
   */
  _initRecorderEvents() {
    // 录音开始事件
    recorderManager.onStart(() => {
      console.log('[Voice] 录音开始');
      this._seconds = 0;
      this.setData({ isRecording: true, recordTime: 0 });
      // 启动计时器
      this._timer = setInterval(() => {
        this._seconds++;
        this.setData({ recordTime: this._seconds });
        // 最长录音 60 秒
        if (this._seconds >= 60) {
          this.stopRecord();
        }
      }, 1000);
    });

    // 录音结束事件
    recorderManager.onStop((res) => {
      console.log('[Voice] 录音结束，文件路径:', res.tempFilePath);
      this._clearTimer();
      this.setData({ isRecording: false });

      // 将录音文件上传到后端进行语音识别
      this._uploadAndRecognize(res.tempFilePath);
    });

    // 录音错误事件
    recorderManager.onError((err) => {
      console.error('[Voice] 录音错误:', err);
      this._clearTimer();
      this.setData({ isRecording: false });
      wx.showToast({ title: '录音失败，请重试', icon: 'none' });
    });
  },

  /**
   * 清除计时器
   */
  _clearTimer() {
    if (this._timer) {
      clearInterval(this._timer);
      this._timer = null;
    }
  },

  // ==================== 录音控制 ====================

  /**
   * 开始录音（长按触发）
   */
  startRecord() {
    if (!this.data.hasPermission) {
      this.requestPermission();
      return;
    }

    // 配置录音参数
    recorderManager.start({
      duration: 60000,        // 最长录音 60 秒
      sampleRate: 16000,      // 采样率 16kHz
      numberOfChannels: 1,    // 单声道
      encodeBitRate: 48000,   // 编码比特率
      format: 'wav'           // 输出格式 WAV
    });
  },

  /**
   * 停止录音（松开触发）
   */
  stopRecord() {
    if (this.data.isRecording) {
      recorderManager.stop();
    }
  },

  /**
   * 取消录音（触摸取消触发）
   */
  cancelRecord() {
    if (this.data.isRecording) {
      recorderManager.stop();
      wx.showToast({ title: '已取消录音', icon: 'none' });
    }
  },

  /**
   * 重新录音
   */
  reRecord() {
    this.setData({
      recognizedText: '',
      parsedIngredients: [],
      recognizeDone: false
    });
  },

  // ==================== 语音识别 ====================

  /**
   * 上传录音文件到后端进行语音识别
   * @param {string} filePath - 录音文件的本地临时路径
   */
  _uploadAndRecognize(filePath) {
    api.upload('/api/voice_recognize', filePath, 'audio', { format: 'wav' })
      .then(res => {
        const text = res.data.text || '';
        const ingredients = res.data.ingredients || [];

        this.setData({
          recognizedText: text,
          parsedIngredients: ingredients,
          recognizeDone: true
        });

        if (!text) {
          wx.showToast({ title: '未识别到语音内容', icon: 'none' });
        }
      })
      .catch(err => {
        console.error('[Voice] 语音识别失败:', err);
        this.setData({ recognizeDone: true });
      });
  },

  // ==================== 结果修正 ====================

  /**
   * 点击修改识别文字
   */
  editText() {
    wx.showModal({
      title: '修改识别文字',
      editable: true,
      content: this.data.recognizedText,
      placeholderText: '请输入正确的内容',
      success: (res) => {
        if (res.confirm && res.content) {
          this.setData({ recognizedText: res.content.trim() });
          // 重新解析修改后的文字
          this._reParseText(res.content.trim());
        }
      }
    });
  },

  /**
   * 重新解析修改后的文字
   */
  _reParseText(text) {
    api.post('/api/parse_text', { text, mode: 'ingredient' }, { silent: true })
      .then(res => {
        this.setData({ parsedIngredients: res.data.ingredients || [] });
      })
      .catch(() => {});
  },

  /**
   * 移除已解析的食材
   */
  removeParsed(e) {
    const index = e.currentTarget.dataset.index;
    const parsedIngredients = [...this.data.parsedIngredients];
    parsedIngredients.splice(index, 1);
    this.setData({ parsedIngredients });
  },

  // ==================== 确认操作 ====================

  /**
   * 确认识别结果并生成菜谱
   */
  confirmAndGenerate() {
    if (this.data.parsedIngredients.length === 0) {
      wx.showToast({ title: '没有可确认的食材', icon: 'none' });
      return;
    }

    // 合并到全局食材列表
    const existing = app.globalData.currentIngredients || [];
    const merged = [...new Set([...existing, ...this.data.parsedIngredients])];
    app.saveIngredients(merged);

    // 调用菜谱生成
    api.post('/api/generate_recipe', {
      ingredients: merged,
      preferences: app.globalData.preferences
    }, { loadingText: '正在生成菜谱...' })
      .then(res => {
        app.globalData.recipeResult = res.data;
        wx.navigateTo({ url: '/pages/result/result' });
      })
      .catch(err => {
        console.error('[Voice] 菜谱生成失败:', err);
      });
  },

  // ==================== 权限管理 ====================

  /**
   * 请求麦克风权限
   */
  requestPermission() {
    wx.authorize({
      scope: 'scope.record',
      success: () => {
        this.setData({ hasPermission: true });
        wx.showToast({ title: '授权成功', icon: 'success' });
      },
      fail: () => {
        // 用户拒绝授权，引导到设置页
        wx.showModal({
          title: '需要麦克风权限',
          content: '请在设置中开启麦克风权限以使用语音功能',
          confirmText: '去设置',
          success: (res) => {
            if (res.confirm) {
              wx.openSetting();
            }
          }
        });
      }
    });
  }
});

/**
 * 图片识别页面 - detect.js
 * 负责图片选择、上传、YOLO 识别调用、结果展示和手动修正
 */

const api = require('../../utils/api');
const app = getApp();

Page({
  data: {
    // 已选择图片的本地临时路径
    imagePath: '',
    // 识别结果列表
    detections: [],
    // 是否正在加载
    loading: false,
    // 是否已完成检测（用于区分"未检测"和"检测无结果"）
    detectDone: false
  },

  // ==================== 图片选择 ====================

  /**
   * 选择图片：弹出选择拍照或从相册选取
   */
  chooseImage() {
    wx.chooseMedia({
      count: 1,                // 只允许选择 1 张
      mediaType: ['image'],    // 仅图片
      sourceType: ['album', 'camera'],  // 相册 + 拍照
      sizeType: ['compressed'],         // 使用压缩图
      success: (res) => {
        const tempPath = res.tempFiles[0].tempFilePath;
        this.setData({
          imagePath: tempPath,
          detections: [],
          detectDone: false
        });
      }
    });
  },

  /**
   * 点击图片预览大图
   */
  previewImage() {
    if (this.data.imagePath) {
      wx.previewImage({
        urls: [this.data.imagePath],
        current: this.data.imagePath
      });
    }
  },

  // ==================== 识别操作 ====================

  /**
   * 开始识别：将图片上传到后端 YOLO 检测接口
   */
  startDetect() {
    if (!this.data.imagePath) {
      wx.showToast({ title: '请先选择图片', icon: 'none' });
      return;
    }

    this.setData({ loading: true, detectDone: false });

    // 调用图片上传和识别接口
    api.upload('/api/detect', this.data.imagePath, 'image')
      .then(res => {
        const ingredients = res.data.ingredients || [];
        // 为每条结果添加百分比显示字段
        const detections = ingredients.map(item => ({
          ...item,
          confidencePercent: (item.confidence * 100).toFixed(1) + '%'
        }));

        this.setData({
          detections: detections,
          loading: false,
          detectDone: true
        });
      })
      .catch(err => {
        console.error('[Detect] 识别失败:', err);
        this.setData({ loading: false, detectDone: true });
      });
  },

  // ==================== 结果修正 ====================

  /**
   * 移除某条识别结果
   * @param {Object} e - 事件对象，包含 data-index
   */
  removeDetection(e) {
    const index = e.currentTarget.dataset.index;
    const detections = [...this.data.detections];
    detections.splice(index, 1);
    this.setData({ detections });
  },

  /**
   * 修改某条识别结果的食材名称
   * 弹出输入框让用户手动修正
   * @param {Object} e - 事件对象
   */
  editDetection(e) {
    const index = e.currentTarget.dataset.index;
    const currentName = this.data.detections[index].ingredient;

    wx.showModal({
      title: '修改食材名称',
      editable: true,
      placeholderText: '请输入正确的食材名称',
      content: currentName,
      success: (res) => {
        if (res.confirm && res.content && res.content.trim()) {
          const detections = [...this.data.detections];
          detections[index].ingredient = res.content.trim();
          this.setData({ detections });
        }
      }
    });
  },

  // ==================== 后续操作 ====================

  /**
   * 继续添加更多食材（返回重新选择图片）
   */
  addMoreIngredients() {
    this.setData({
      imagePath: '',
      detections: [],
      detectDone: false
    });
  },

  /**
   * 确认识别结果，合并到全局食材列表并生成菜谱
   */
  confirmAndGenerate() {
    if (this.data.detections.length === 0) {
      wx.showToast({ title: '没有可确认的食材', icon: 'none' });
      return;
    }

    // 提取食材名称列表
    const newIngredients = this.data.detections.map(d => d.ingredient);

    // 合并到全局食材列表（去重）
    const existing = app.globalData.currentIngredients || [];
    const merged = [...new Set([...existing, ...newIngredients])];
    app.saveIngredients(merged);

    // 调用菜谱生成接口
    api.post('/api/generate_recipe', {
      ingredients: merged,
      preferences: app.globalData.preferences
    }, { loadingText: '正在生成菜谱...' })
      .then(res => {
        app.globalData.recipeResult = res.data;
        wx.navigateTo({ url: '/pages/result/result' });
      })
      .catch(err => {
        console.error('[Detect] 菜谱生成失败:', err);
      });
  },

  /**
   * 跳转到文字输入页面
   */
  goToTextInput() {
    wx.switchTab({ url: '/pages/text-input/text-input' });
  }
});

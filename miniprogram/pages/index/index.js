/**
 * 首页 - index.js
 * 首页逻辑：管理食材列表、偏好设置、页面跳转
 */

// 引入 API 请求模块
const api = require('../../utils/api');

// 获取全局应用实例
const app = getApp();

Page({
  /**
   * 页面数据
   */
  data: {
    // 当前已识别的食材列表
    ingredients: [],
    // 用户偏好
    preferences: {
      taste: '',
      difficulty: '',
      servings: 2,
      avoid: []
    },
    // 口味选项（从后端获取）
    tasteOptions: ['不辣', '微辣', '中辣', '酸甜', '清淡'],
    // 难度选项
    difficultyOptions: ['简单', '中等', '困难']
  },

  /**
   * 页面显示时刷新数据
   * 从全局数据同步食材列表（其他页面可能新增了食材）
   */
  onShow() {
    this.setData({
      ingredients: app.globalData.currentIngredients,
      preferences: app.globalData.preferences
    });
  },

  /**
   * 页面加载时初始化
   */
  onLoad() {
    // 从后端获取配置选项
    this._loadConfig();
  },

  /**
   * 从后端获取配置信息（食材类别、口味选项等）
   */
  _loadConfig() {
    api.get('/api/config', {}, { silent: true })
      .then(res => {
        const config = res.data;
        this.setData({
          tasteOptions: config.taste_options || this.data.tasteOptions,
          difficultyOptions: config.difficulty_options || this.data.difficultyOptions
        });
      })
      .catch(() => {
        // 配置加载失败使用默认值，不阻断使用
        console.warn('[Index] 配置加载失败，使用默认值');
      });
  },

  // ==================== 页面跳转方法 ====================

  /** 跳转到图片识别页面 */
  goToDetect() {
    wx.navigateTo({ url: '/pages/detect/detect' });
  },

  /** 跳转到文字输入页面（Tab 页） */
  goToTextInput() {
    wx.switchTab({ url: '/pages/text-input/text-input' });
  },

  /** 跳转到语音输入页面（Tab 页） */
  goToVoiceInput() {
    wx.switchTab({ url: '/pages/voice-input/voice-input' });
  },

  // ==================== 食材管理方法 ====================

  /**
   * 点击标签移除食材
   * @param {Object} e - 事件对象，包含 data-index
   */
  removeIngredient(e) {
    const index = e.currentTarget.dataset.index;
    const ingredients = [...this.data.ingredients];
    ingredients.splice(index, 1);

    this.setData({ ingredients });
    // 同步到全局和本地缓存
    app.saveIngredients(ingredients);
  },

  // ==================== 偏好设置方法 ====================

  /** 选择口味偏好 */
  selectTaste(e) {
    const taste = e.currentTarget.dataset.value;
    const preferences = { ...this.data.preferences, taste };
    this.setData({ preferences });
    app.savePreferences(preferences);
  },

  /** 选择难度偏好 */
  selectDifficulty(e) {
    const difficulty = e.currentTarget.dataset.value;
    const preferences = { ...this.data.preferences, difficulty };
    this.setData({ preferences });
    app.savePreferences(preferences);
  },

  /** 增加用餐人数 */
  increaseServings() {
    const servings = Math.min(this.data.preferences.servings + 1, 20);
    const preferences = { ...this.data.preferences, servings };
    this.setData({ preferences });
    app.savePreferences(preferences);
  },

  /** 减少用餐人数 */
  decreaseServings() {
    const servings = Math.max(this.data.preferences.servings - 1, 1);
    const preferences = { ...this.data.preferences, servings };
    this.setData({ preferences });
    app.savePreferences(preferences);
  },

  // ==================== 菜谱生成 ====================

  /**
   * 点击生成菜谱按钮
   * 将食材列表和偏好发送到后端，跳转到结果页面
   */
  generateRecipe() {
    if (this.data.ingredients.length === 0) {
      wx.showToast({ title: '请先添加食材', icon: 'none' });
      return;
    }

    // 调用后端菜谱生成接口
    api.post('/api/generate_recipe', {
      ingredients: this.data.ingredients,
      preferences: this.data.preferences
    }, { loadingText: '正在生成菜谱...' })
      .then(res => {
        // 将生成结果存储到全局数据
        app.globalData.recipeResult = res.data;
        // 跳转到结果展示页面
        wx.navigateTo({ url: '/pages/result/result' });
      })
      .catch(err => {
        console.error('[Index] 菜谱生成失败:', err);
      });
  }
});

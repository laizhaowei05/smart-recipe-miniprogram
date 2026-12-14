/**
 * 文本输入页面 - text-input.js
 * 负责文本输入、食材解析、快捷标签、忌口设置、采购清单生成
 */

const api = require('../../utils/api');
const app = getApp();

Page({
  data: {
    // 当前模式：ingredient=食材模式, dish=菜品模式
    currentMode: 'ingredient',
    // 文本输入框内容
    inputText: '',
    // 菜品名称输入
    dishInput: '',
    // 后端返回的食材类别列表
    ingredientCategories: [],
    // 快捷标签选中状态
    quickTags: {},
    // 忌口食材列表
    avoidList: {},
    // 解析后的食材列表
    parsedIngredients: []
  },

  /**
   * 页面加载时初始化
   */
  onLoad() {
    this._loadCategories();
  },

  /**
   * 页面显示时同步数据
   */
  onShow() {
    // 恢复忌口设置
    const prefs = app.globalData.preferences;
    if (prefs && prefs.avoid) {
      const avoidMap = {};
      prefs.avoid.forEach(item => { avoidMap[item] = true; });
      this.setData({ avoidList: avoidMap });
    }
  },

  /**
   * 从后端获取食材类别列表
   */
  _loadCategories() {
    api.get('/api/config', {}, { silent: true })
      .then(res => {
        this.setData({
          ingredientCategories: res.data.ingredient_categories || []
        });
      })
      .catch(() => {
        // 使用默认类别
        this.setData({
          ingredientCategories: ['番茄', '鸡蛋', '土豆', '胡萝卜', '青椒',
            '洋葱', '黄瓜', '茄子', '西兰花', '鸡胸肉']
        });
      });
  },

  // ==================== 模式切换 ====================

  /**
   * 切换输入模式（食材/菜品）
   */
  switchMode(e) {
    const mode = e.currentTarget.dataset.mode;
    this.setData({ currentMode: mode });
  },

  // ==================== 食材模式方法 ====================

  /**
   * 监听文本输入变化
   */
  onInputChange(e) {
    this.setData({ inputText: e.detail.value });
  },

  /**
   * 点击快捷标签：切换选中/取消选中
   */
  toggleQuickTag(e) {
    const name = e.currentTarget.dataset.name;
    const quickTags = { ...this.data.quickTags };
    quickTags[name] = !quickTags[name];
    this.setData({ quickTags });

    // 同步更新输入框文本
    this._syncInputText();
  },

  /**
   * 将快捷标签选中的食材同步到输入框
   */
  _syncInputText() {
    const selected = Object.keys(this.data.quickTags).filter(k => this.data.quickTags[k]);
    // 合并手动输入的内容
    const manualText = this.data.inputText.trim();
    if (manualText && !selected.includes(manualText)) {
      this.setData({
        inputText: [...selected, manualText].join('，')
      });
    } else {
      this.setData({ inputText: selected.join('，') });
    }
  },

  /**
   * 切换忌口食材
   */
  toggleAvoid(e) {
    const name = e.currentTarget.dataset.name;
    const avoidList = { ...this.data.avoidList };
    avoidList[name] = !avoidList[name];
    this.setData({ avoidList });
  },

  /**
   * 点击解析按钮：调用后端文本解析接口
   */
  parseIngredients() {
    const text = this.data.inputText.trim();
    if (!text) {
      wx.showToast({ title: '请输入食材', icon: 'none' });
      return;
    }

    api.post('/api/parse_text', {
      text: text,
      mode: 'ingredient'
    }, { loadingText: '解析中...' })
      .then(res => {
        const ingredients = res.data.ingredients || [];
        this.setData({ parsedIngredients: ingredients });

        if (ingredients.length === 0) {
          wx.showToast({ title: '未识别到食材，请检查输入', icon: 'none' });
        }
      })
      .catch(err => {
        console.error('[TextInput] 解析失败:', err);
      });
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

  /**
   * 清空已解析结果
   */
  clearParsed() {
    this.setData({ parsedIngredients: [] });
  },

  /**
   * 确认解析结果并生成菜谱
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

    // 保存忌口设置
    const avoidArr = Object.keys(this.data.avoidList).filter(k => this.data.avoidList[k]);
    const prefs = { ...app.globalData.preferences, avoid: avoidArr };
    app.savePreferences(prefs);

    // 调用菜谱生成
    api.post('/api/generate_recipe', {
      ingredients: merged,
      preferences: prefs
    }, { loadingText: '正在生成菜谱...' })
      .then(res => {
        app.globalData.recipeResult = res.data;
        wx.navigateTo({ url: '/pages/result/result' });
      })
      .catch(err => {
        console.error('[TextInput] 菜谱生成失败:', err);
      });
  },

  // ==================== 菜品模式方法 ====================

  /**
   * 监听菜品名称输入
   */
  onDishInput(e) {
    this.setData({ dishInput: e.detail.value });
  },

  /**
   * 生成采购清单
   */
  generateShoppingList() {
    const dishName = this.data.dishInput.trim();
    if (!dishName) {
      wx.showToast({ title: '请输入菜品名称', icon: 'none' });
      return;
    }

    api.post('/api/generate_shopping_list', {
      dish_name: dishName
    }, { loadingText: '正在生成采购清单...' })
      .then(res => {
        app.globalData.recipeResult = res.data;
        wx.navigateTo({ url: '/pages/result/result' });
      })
      .catch(err => {
        console.error('[TextInput] 采购清单生成失败:', err);
      });
  }
});

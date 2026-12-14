/**
 * AI食谱小程序 - 全局入口文件
 * 负责小程序的初始化、全局数据管理和生命周期监听
 */

App({
  /**
   * 全局数据对象
   * 存储所有页面共享的数据（服务器地址、用户食材列表等）
   */
  globalData: {
    // ⚠️ 关键配置: 后端服务地址（局域网IP + 端口）
    // 当前电脑IP: 10.141.97.151
    baseUrl: 'http://10.141.97.151:5000',
    // 当前已识别/输入的食材列表（三通道共享）
    currentIngredients: [],
    // 用户偏好设置
    preferences: {
      taste: '',        // 口味偏好
      difficulty: '',   // 难度要求
      servings: 2,      // 用餐人数
      avoid: []         // 忌口食材
    }
  },

  /**
   * 小程序启动时执行的初始化逻辑
   */
  onLaunch() {
    console.log('[App] 小程序启动');
    // 从本地缓存恢复历史食材数据
    this._restoreLocalData();
  },

  /**
   * 从本地缓存恢复数据
   * 支持文字/语音录入记录的本地持久化
   */
  _restoreLocalData() {
    try {
      // 恢复历史食材列表
      const savedIngredients = wx.getStorageSync('currentIngredients');
      if (savedIngredients) {
        this.globalData.currentIngredients = JSON.parse(savedIngredients);
      }
      // 恢复用户偏好
      const savedPrefs = wx.getStorageSync('preferences');
      if (savedPrefs) {
        this.globalData.preferences = JSON.parse(savedPrefs);
      }
    } catch (e) {
      console.warn('[App] 本地数据恢复失败:', e);
    }
  },

  /**
   * 保存食材列表到本地缓存
   * @param {Array} ingredients - 食材名称数组
   */
  saveIngredients(ingredients) {
    this.globalData.currentIngredients = ingredients;
    try {
      wx.setStorageSync('currentIngredients', JSON.stringify(ingredients));
    } catch (e) {
      console.warn('[App] 本地缓存保存失败:', e);
    }
  },

  /**
   * 保存用户偏好到本地缓存
   * @param {Object} preferences - 偏好配置对象
   */
  savePreferences(preferences) {
    this.globalData.preferences = preferences;
    try {
      wx.setStorageSync('preferences', JSON.stringify(preferences));
    } catch (e) {
      console.warn('[App] 偏好缓存保存失败:', e);
    }
  }
});

/**
 * 菜谱结果页面 - result.js
 * 负责展示菜谱详情或采购清单，支持多菜品切换
 */

const app = getApp();

Page({
  data: {
    // 完整的菜谱/清单数据
    resultData: null,
    // 当前展示的菜品索引
    currentDishIndex: 0,
    // 当前展示的菜品详情
    currentDish: null
  },

  /**
   * 页面加载时获取并展示菜谱数据
   */
  onLoad() {
    const resultData = app.globalData.recipeResult;

    if (!resultData) {
      wx.showToast({ title: '暂无菜谱数据', icon: 'none' });
      return;
    }

    this.setData({ resultData });

    // 如果是菜谱模式，默认展示第一道菜
    if (resultData.recipes && resultData.recipes.length > 0) {
      this.setData({
        currentDish: resultData.recipes[0],
        currentDishIndex: 0
      });
    }
  },

  /**
   * 切换查看不同菜品
   * @param {Object} e - 事件对象，包含 data-index
   */
  switchDish(e) {
    const index = e.currentTarget.dataset.index;
    this.setData({
      currentDishIndex: index,
      currentDish: this.data.resultData.recipes[index]
    });
  },

  /**
   * 返回上一页重新录入
   */
  goBack() {
    wx.navigateBack({ delta: 1 });
  },

  /**
   * 返回首页
   */
  goHome() {
    wx.switchTab({ url: '/pages/index/index' });
  }
});

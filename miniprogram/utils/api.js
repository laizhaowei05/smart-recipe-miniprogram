/**
 * API 请求封装模块
 * 统一封装 wx.request，提供 GET/POST 方法
 * 自动拼接 baseUrl、处理错误和超时
 */

// 获取全局应用实例
const app = getApp();

/**
 * 基础请求方法
 * 自动拼接后端地址、设置超时、统一错误处理
 * @param {string} url - 接口路径（如 /api/detect）
 * @param {string} method - 请求方法（GET/POST）
 * @param {Object} data - 请求数据
 * @param {Object} options - 额外配置
 * @returns {Promise} 请求结果 Promise
 */
function request(url, method = 'GET', data = {}, options = {}) {
  return new Promise((resolve, reject) => {
    // 显示加载提示（可通过 options 关闭）
    if (!options.silent) {
      wx.showLoading({ title: options.loadingText || '加载中...', mask: true });
    }

    wx.request({
      // 拼接完整请求地址
      url: `${app.globalData.baseUrl}${url}`,
      method: method,
      data: data,
      // 请求超时时间（毫秒）
      timeout: options.timeout || 30000,
      header: {
        'Content-Type': 'application/json',
        ...options.header
      },
      /**
       * 请求成功回调
       * 根据业务 code 判断是否成功
       */
      success(res) {
        wx.hideLoading();
        const data = res.data;
        // 业务状态码 200 表示成功
        if (data && data.code === 200) {
          resolve(data);
        } else {
          // 业务错误：弹出提示并拒绝
          const msg = (data && data.message) || '请求失败';
          wx.showToast({ title: msg, icon: 'none', duration: 2000 });
          reject(new Error(msg));
        }
      },
      /**
       * 请求失败回调
       * 处理网络错误、超时等异常
       */
      fail(err) {
        wx.hideLoading();
        let errMsg = '网络请求失败';
        if (err.errMsg && err.errMsg.includes('timeout')) {
          errMsg = '请求超时，请检查网络连接';
        } else if (err.errMsg && err.errMsg.includes('fail')) {
          errMsg = '无法连接服务器，请确认服务已启动';
        }
        wx.showToast({ title: errMsg, icon: 'none', duration: 2000 });
        reject(new Error(errMsg));
      }
    });
  });
}

/**
 * 上传文件方法（用于图片和语音上传）
 * @param {string} url - 接口路径
 * @param {string} filePath - 本地文件路径
 * @param {string} name - 文件对应的表单字段名
 * @param {Object} formData - 额外的表单数据
 * @returns {Promise} 上传结果 Promise
 */
function uploadFile(url, filePath, name = 'file', formData = {}) {
  return new Promise((resolve, reject) => {
    wx.showLoading({ title: '上传中...', mask: true });

    wx.uploadFile({
      url: `${app.globalData.baseUrl}${url}`,
      filePath: filePath,
      name: name,
      formData: formData,
      timeout: 60000,
      /**
       * 上传成功回调
       * 注意：wx.uploadFile 的 success 只表示上传完成
       * 需要解析 response 判断业务状态
       */
      success(res) {
        wx.hideLoading();
        try {
          const data = JSON.parse(res.data);
          if (data.code === 200) {
            resolve(data);
          } else {
            const msg = data.message || '上传失败';
            wx.showToast({ title: msg, icon: 'none', duration: 2000 });
            reject(new Error(msg));
          }
        } catch (e) {
          reject(new Error('响应数据解析失败'));
        }
      },
      /**
       * 上传失败回调
       */
      fail(err) {
        wx.hideLoading();
        wx.showToast({ title: '上传失败，请重试', icon: 'none', duration: 2000 });
        reject(new Error('上传失败'));
      }
    });
  });
}

// 导出封装方法
module.exports = {
  get: (url, data, options) => request(url, 'GET', data, options),
  post: (url, data, options) => request(url, 'POST', data, options),
  upload: uploadFile
};

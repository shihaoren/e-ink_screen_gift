import type {AxiosRequestConfig, AxiosResponse, InternalAxiosRequestConfig} from 'axios'
import axios  from 'axios'

// 设置全局请求头
axios.defaults.headers['Content-Type'] = 'application/json;charset=utf-8'

// 创建axios实例
const service = axios.create({
  baseURL: 'https://dicerun.cn', // 公共请求地址
  // baseURL: 'http://localhost:9995', // 公共请求地址
  timeout: 10000, // 请求超时
})

// 参数处理函数
function tansParams(params: Record<string, any>): string {
  let result = ''
  for (const propName of Object.keys(params)) {
    const value = params[propName]
    const part = encodeURIComponent(propName) + '='
    if (value !== null && value !== '' && typeof value !== 'undefined') {
      if (typeof value === 'object') {
        for (const key of Object.keys(value)) {
          if (
              value[key] !== null &&
              value[key] !== '' &&
              typeof value[key] !== 'undefined'
          ) {
            const paramsKey = `${propName}[${key}]`
            const subPart = encodeURIComponent(paramsKey) + '='
            result += subPart + encodeURIComponent(value[key]) + '&'
          }
        }
      } else {
        result += part + encodeURIComponent(value) + '&'
      }
    }
  }
  return result
}


// 请求拦截器
service.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
        // 确保 params 存在
        if (!config.params) {
            config.params = {};
        }
        // 设置语言参数
        config.params.language = localStorage.getItem('lang');

        // get 请求参数拼接
        if (config.method === 'get' && config.params) {
            if (!config.url) {
                throw new Error('Request URL is missing');
            }
            let url = config.url + '?' + tansParams(config.params);
            url = url.slice(0, -1);
            config.params = {};
            config.url = url;
        }

        // post / put 请求防重复提交逻辑
        if ( (config.method === 'post' || config.method === 'put')) {
            const requestObj = {
                url: config.url,
                data: typeof config.data === 'object' ? JSON.stringify(config.data) : config.data,
                time: new Date().getTime(),
            };
            const requestSize = JSON.stringify(requestObj).length; // 字符串长度即可
            const limitSize = 5 * 1024 * 1024; // 限制存放数据5M
            if (requestSize >= limitSize) {
                console.warn(
                    `[${config.url}]: 请求数据大小超出允许的5M限制，无法进行防重复提交验证。`
                );
                return config;
            }
        }

        return config;
    },
    (error) => {
        console.error(error);
        return Promise.reject(error);
    }
);

// 响应拦截器
service.interceptors.response.use(
    (res: AxiosResponse<any>) => {
      const code: number = res.data.code || 200
      const msg: string = res.data.msg

      // 二进制数据则直接返回
      if (res.request.responseType === 'blob' || res.request.responseType === 'arraybuffer') {
        return res.data
      }

      if (code === 500) {
        return Promise.reject(new Error(msg))
      } else if (code === 601) {
        return Promise.reject('error')
      } else if (code !== 200) {
        return Promise.reject('error')
      } else {
        return res.data
      }
    },
    (error) => {
      console.error('err' + error)
      let { message } = error

      if (message === 'Network Error') {
        message = '后端接口连接异常'
      } else if (message.includes('timeout')) {
        message = '系统接口请求超时'
      } else if (message.includes('Request failed with status code')) {
        message = '系统接口' + message.substr(message.length - 3) + '异常'
      }
      return Promise.reject(error)
    }
)

export default service

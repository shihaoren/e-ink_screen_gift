

export interface RealtimeWeather {
    temperature: string;
    humidity: string;
    info: string;
    wid: string;
    direct: string;
    power: string;
    aqi: string;
}

// 定义 API 返回数据类型（只写需要的部分）
export interface WeatherApiResponse {
    reason: string;
    error_code: number;
    result: {
        city: string;
        realtime: RealtimeWeather;
        future?: any[];
    };
}
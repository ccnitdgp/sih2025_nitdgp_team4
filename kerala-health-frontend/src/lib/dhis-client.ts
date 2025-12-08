import axios, { AxiosInstance, AxiosRequestConfig } from "axios";

// DHIS2 Configuration
const DHIS2_BASE_URL =
  process.env.NEXT_PUBLIC_DHIS2_URL || "http://localhost:8080";
const DHIS2_USERNAME = process.env.NEXT_PUBLIC_DHIS2_USERNAME || "admin";
const DHIS2_PASSWORD = process.env.NEXT_PUBLIC_DHIS2_PASSWORD || "district";

class DHIS2Client {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: `${DHIS2_BASE_URL}/api`,
      headers: {
        "Content-Type": "application/json",
      },
      auth: {
        username: DHIS2_USERNAME,
        password: DHIS2_PASSWORD,
      },
    });

    // Request interceptor for logging
    this.client.interceptors.request.use(
      (config) => {
        console.log(`[DHIS2] ${config.method?.toUpperCase()} ${config.url}`);
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        console.error("[DHIS2 Error]", error.response?.data || error.message);
        return Promise.reject(error);
      }
    );
  }

  // Generic GET request
  async get<T>(endpoint: string, config?: AxiosRequestConfig): Promise<T> {
    const response = await this.client.get<T>(endpoint, config);
    return response.data;
  }

  // Generic POST request
  async post<T>(
    endpoint: string,
    data?: any,
    config?: AxiosRequestConfig
  ): Promise<T> {
    const response = await this.client.post<T>(endpoint, data, config);
    return response.data;
  }

  // Generic PUT request
  async put<T>(
    endpoint: string,
    data?: any,
    config?: AxiosRequestConfig
  ): Promise<T> {
    const response = await this.client.put<T>(endpoint, data, config);
    return response.data;
  }

  // Generic DELETE request
  async delete<T>(endpoint: string, config?: AxiosRequestConfig): Promise<T> {
    const response = await this.client.delete<T>(endpoint, config);
    return response.data;
  }

  // PATCH request
  async patch<T>(
    endpoint: string,
    data?: any,
    config?: AxiosRequestConfig
  ): Promise<T> {
    const response = await this.client.patch<T>(endpoint, data, config);
    return response.data;
  }
}

// Export singleton instance
export const dhis2Client = new DHIS2Client();

// Export types
export interface DHIS2Response<T> {
  httpStatus: string;
  httpStatusCode: number;
  status: string;
  message?: string;
  response?: T;
}

export interface DHIS2ListResponse<T> {
  pager: {
    page: number;
    pageCount: number;
    total: number;
    pageSize: number;
  };
  [key: string]: T[] | any; // Dynamic key based on resource type
}

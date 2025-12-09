// API Configuration
// Direct backend URL - CORS is already configured on the backend
export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://172.16.88.106:8000';

// Default credentials for doctor role (from smoke test)
// In production, this should come from user login
const DOCTOR_CREDENTIALS = btoa('9700000001:doctor123');

// API Client Helper
export async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  
  console.log('[API] Request:', {
    url,
    method: options?.method || 'GET',
    headers: options?.headers,
  });

  try {
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Basic ${DOCTOR_CREDENTIALS}`,
        ...options?.headers,
      },
    });

    console.log('[API] Response:', {
      status: response.status,
      statusText: response.statusText,
      ok: response.ok,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      
      // Handle array of validation errors
      let errorMessage = `API Error: ${response.statusText}`;
      if (errorData.detail) {
        if (Array.isArray(errorData.detail)) {
          // Format validation errors
          errorMessage = errorData.detail
            .map((err: any) => `${err.loc?.join('.') || 'field'}: ${err.msg}`)
            .join(', ');
        } else if (typeof errorData.detail === 'string') {
          errorMessage = errorData.detail;
        } else {
          errorMessage = JSON.stringify(errorData.detail);
        }
      }
      
      console.error('[API] Error:', errorMessage, errorData);
      throw new Error(errorMessage);
    }

    const data = await response.json();
    console.log('[API] Success:', data);
    return data;
  } catch (error) {
    console.error('[API] Request failed:', error);
    throw error;
  }
}

// Patient/Migrant API
export const patientAPI = {
  create: async (patientData: {
    name: string;
    age: number;
    gender: 'male' | 'female' | 'other';
    phone: string;
    aadhar_id?: string;
    abha_id?: string;
    medical_history?: Record<string, any>;
    district_id?: string;
    organisation_id?: string;
  }) => {
    // The backend uses /migrants endpoint
    // Note: This requires authorization header
    return apiClient('/migrants', {
      method: 'POST',
      body: JSON.stringify(patientData),
    });
  },

  list: async (params?: { skip?: number; limit?: number }) => {
    const queryParams = new URLSearchParams();
    if (params?.skip) queryParams.append('skip', params.skip.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());
    
    return apiClient(`/migrants?${queryParams.toString()}`, {
      method: 'GET',
    });
  },

  getByUmid: async (umid: string) => {
    return apiClient(`/migrants/by-umid/${umid}`, {
      method: 'GET',
    });
  },

  getById: async (id: string) => {
    return apiClient(`/migrants/${id}`, {
      method: 'GET',
    });
  },
};

// Consultation API
export const consultationAPI = {
  create: async (consultationData: {
    migrant_id: string;
    consultation_type: 'in_person' | 'telemedicine' | 'emergency';
    symptoms?: string;
    diagnosis?: string;
    prescription?: string;
    notes?: string;
    follow_up_date?: string;
  }) => {
    return apiClient('/consultations', {
      method: 'POST',
      body: JSON.stringify(consultationData),
    });
  },

  list: async (params?: { skip?: number; limit?: number }) => {
    const queryParams = new URLSearchParams();
    if (params?.skip) queryParams.append('skip', params.skip.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());
    
    return apiClient(`/consultations?${queryParams.toString()}`, {
      method: 'GET',
    });
  },

  getById: async (id: string) => {
    return apiClient(`/consultations/${id}`, {
      method: 'GET',
    });
  },

  getHistoryByMigrant: async (migrantId: string) => {
    return apiClient(`/consultations/migrant/${migrantId}/history`, {
      method: 'GET',
    });
  },

  complete: async (id: string, data: {
    diagnosis: string;
    prescription?: string;
    notes?: string;
    follow_up_date?: string;
  }) => {
    return apiClient(`/consultations/${id}/complete`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
};

// Authentication API
export const authAPI = {
  login: async (credentials: { username: string; password: string }) => {
    return apiClient('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
  },

  me: async () => {
    return apiClient('/auth/me', {
      method: 'GET',
    });
  },

  changePassword: async (data: { 
    current_password: string; 
    new_password: string 
  }) => {
    return apiClient('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },
};

// Districts API
export const districtAPI = {
  list: async () => {
    return apiClient('/districts', {
      method: 'GET',
    });
  },

  getById: async (id: string) => {
    return apiClient(`/districts/${id}`, {
      method: 'GET',
    });
  },
};

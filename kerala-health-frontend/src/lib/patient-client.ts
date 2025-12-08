/**
 * Client-side wrapper for patient API calls
 * This calls the Next.js API routes instead of DHIS2 directly
 */

export interface PatientFormData {
  firstName: string;
  lastName: string;
  dateOfBirth: string;
  gender: "Male" | "Female" | "Other";
  phoneNumber?: string;
  address?: string;
  district: string;
  taluk?: string;
  village?: string;
  [key: string]: any;
}

export interface DynamicPatientConfig {
  trackedEntityTypeName?: string;
  programName?: string;
  attributeMapping?: Record<string, string>;
}

class PatientClient {
  private baseUrl = "/api/dhis2/patients";

  /**
   * Create a new patient
   */
  async createPatient(
    patientData: PatientFormData,
    orgUnitId: string,
    config?: Partial<DynamicPatientConfig>
  ): Promise<any> {
    const response = await fetch(this.baseUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        patientData,
        orgUnitId,
        config,
      }),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || "Failed to create patient");
    }

    return response.json();
  }

  /**
   * Get all patients with pagination
   */
  async getPatients(params?: {
    orgUnit?: string;
    page?: number;
    pageSize?: number;
    query?: string;
  }): Promise<any> {
    const queryParams = new URLSearchParams();
    if (params?.orgUnit) queryParams.set("orgUnit", params.orgUnit);
    if (params?.page) queryParams.set("page", params.page.toString());
    if (params?.pageSize) queryParams.set("pageSize", params.pageSize.toString());
    if (params?.query) queryParams.set("query", params.query);

    const url = `${this.baseUrl}?${queryParams.toString()}`;
    const response = await fetch(url);

    if (!response.ok) {
      throw new Error("Failed to fetch patients");
    }

    const result = await response.json();
    return result.data;
  }

  /**
   * Get a single patient by ID
   */
  async getPatientById(patientId: string): Promise<any> {
    const response = await fetch(`${this.baseUrl}/${patientId}`);

    if (!response.ok) {
      throw new Error("Failed to fetch patient");
    }

    const result = await response.json();
    return result.data;
  }

  /**
   * Update patient information
   */
  async updatePatient(
    patientId: string,
    patientData: Partial<PatientFormData>,
    orgUnitId: string
  ): Promise<any> {
    const response = await fetch(`${this.baseUrl}/${patientId}`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        patientData,
        orgUnitId,
      }),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || "Failed to update patient");
    }

    return response.json();
  }

  /**
   * Delete a patient
   */
  async deletePatient(patientId: string): Promise<any> {
    const response = await fetch(`${this.baseUrl}/${patientId}`, {
      method: "DELETE",
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || "Failed to delete patient");
    }

    return response.json();
  }
}

export const patientClient = new PatientClient();
export { PatientClient };

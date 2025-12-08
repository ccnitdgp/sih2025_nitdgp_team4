import { dhis2Client, DHIS2ListResponse } from "./dhis-client";
import { metadataService } from "./metadata-service";

// Types based on DHIS2 Tracker
export interface TrackedEntity {
  trackedEntity?: string;
  trackedEntityType: string;
  orgUnit: string;
  attributes: TrackedEntityAttribute[];
  enrollments?: Enrollment[];
}

export interface TrackedEntityAttribute {
  attribute: string;
  value: string;
}

export interface Enrollment {
  enrollment?: string;
  program: string;
  orgUnit: string;
  enrollmentDate: string;
  incidentDate: string;
  status: "ACTIVE" | "COMPLETED" | "CANCELLED";
}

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
  [key: string]: any; // Allow dynamic fields
}

export interface DynamicPatientConfig {
  trackedEntityTypeName?: string; // e.g., "Person" or use ID
  programName?: string; // e.g., "Patient Program" or use ID
  attributeMapping?: Record<string, string>; // Map form field to attribute name/ID
}

// Service class for patient operations with dynamic metadata
export class PatientService {
  private config: DynamicPatientConfig = {
    trackedEntityTypeName: "Person", // Default, can be overridden
    programName: undefined,
    attributeMapping: {
      firstName: "First name",
      lastName: "Last name",
      dateOfBirth: "Date of birth",
      gender: "Gender",
      phoneNumber: "Phone number",
      address: "Address",
      district: "District",
      taluk: "Taluk",
      village: "Village",
    },
  };

  /**
   * Set custom configuration for patient service
   */
  setConfig(config: Partial<DynamicPatientConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Get tracked entity type ID dynamically
   */
  private async getTrackedEntityTypeId(): Promise<string> {
    if (!this.config.trackedEntityTypeName) {
      throw new Error("Tracked entity type name not configured");
    }

    const type = await metadataService.getTrackedEntityType(
      this.config.trackedEntityTypeName
    );
    if (!type) {
      throw new Error(
        `Tracked entity type '${this.config.trackedEntityTypeName}' not found`
      );
    }
    return type.id;
  }

  /**
   * Get attribute ID by name dynamically
   */
  private async getAttributeId(fieldName: string): Promise<string | null> {
    const attributeName = this.config.attributeMapping?.[fieldName];
    if (!attributeName) return null;

    const attribute = await metadataService.getAttribute(attributeName);
    return attribute?.id || null;
  }

  /**
   * Build attributes array from form data dynamically
   */
  private async buildAttributes(
    formData: PatientFormData
  ): Promise<TrackedEntityAttribute[]> {
    const attributes: TrackedEntityAttribute[] = [];

    for (const [fieldName, value] of Object.entries(formData)) {
      if (value === undefined || value === null || value === "") continue;

      const attributeId = await this.getAttributeId(fieldName);
      if (attributeId) {
        attributes.push({
          attribute: attributeId,
          value: String(value),
        });
      }
    }

    return attributes;
  }

  /**
   * Get all tracked entity types (to find your patient type)
   */
  async getTrackedEntityTypes() {
    return metadataService.getAllTrackedEntityTypes();
  }

  /**
   * Get all tracked entity attributes
   */
  async getTrackedEntityAttributes() {
    const metadata = await metadataService.getMetadata();
    return Array.from(metadata.attributesByName.values()).filter(
      (attr) => attr.id.length === 11 // Filter duplicates
    );
  }

  /**
   * Create a new patient (dynamic version)
   */
  async createPatient(
    patientData: PatientFormData,
    orgUnitId: string
  ): Promise<any> {
    const trackedEntityTypeId = await this.getTrackedEntityTypeId();
    const attributes = await this.buildAttributes(patientData);

    const trackedEntity: TrackedEntity = {
      trackedEntityType: trackedEntityTypeId,
      orgUnit: orgUnitId,
      attributes,
    };

    // Add enrollment if program is configured
    if (this.config.programName) {
      const program = await metadataService.getProgram(this.config.programName);
      if (program) {
        trackedEntity.enrollments = [
          {
            program: program.id,
            orgUnit: orgUnitId,
            enrollmentDate: new Date().toISOString().split("T")[0],
            incidentDate: new Date().toISOString().split("T")[0],
            status: "ACTIVE",
          },
        ];
      }
    }

    return dhis2Client.post("/tracker", {
      trackedEntities: [trackedEntity],
    });
  }

  /**
   * Get all patients with pagination (dynamic version)
   */
  async getPatients(params?: {
    orgUnit?: string;
    page?: number;
    pageSize?: number;
    query?: string;
  }) {
    const trackedEntityTypeId = await this.getTrackedEntityTypeId();

    const queryParams: any = {
      trackedEntityType: trackedEntityTypeId,
      ouMode: "DESCENDANTS",
      fields:
        "trackedEntity,trackedEntityType,orgUnit,attributes[attribute,value,displayName]",
      page: params?.page || 1,
      pageSize: params?.pageSize || 50,
    };

    if (params?.orgUnit) {
      queryParams.orgUnit = params.orgUnit;
    }

    if (params?.query) {
      queryParams.query = params.query;
    }

    return dhis2Client.get("/tracker/trackedEntities", { params: queryParams });
  }

  /**
   * Get a single patient by ID
   */
  async getPatientById(trackedEntityId: string) {
    return dhis2Client.get(`/tracker/trackedEntities/${trackedEntityId}`, {
      params: {
        fields: "*",
      },
    });
  }

  /**
   * Update patient information (dynamic version)
   */
  async updatePatient(
    trackedEntityId: string,
    patientData: Partial<PatientFormData>,
    orgUnitId: string
  ) {
    const trackedEntityTypeId = await this.getTrackedEntityTypeId();
    const attributes = await this.buildAttributes(patientData as PatientFormData);

    return dhis2Client.put(`/tracker`, {
      trackedEntities: [
        {
          trackedEntity: trackedEntityId,
          trackedEntityType: trackedEntityTypeId,
          orgUnit: orgUnitId,
          attributes,
        },
      ],
    });
  }

  /**
   * Delete a patient
   */
  async deletePatient(trackedEntityId: string) {
    return dhis2Client.delete(`/tracker/trackedEntities/${trackedEntityId}`);
  }

  /**
   * Search patients by attribute value (dynamic version)
   */
  async searchPatients(
    attributeNameOrId: string,
    searchValue: string,
    orgUnitId?: string
  ) {
    const trackedEntityTypeId = await this.getTrackedEntityTypeId();

    // Try to get attribute ID if name is provided
    let attributeId = attributeNameOrId;
    if (attributeNameOrId.length !== 11) {
      // Not a DHIS2 ID, try to find by name
      const attribute = await metadataService.getAttribute(attributeNameOrId);
      if (attribute) {
        attributeId = attribute.id;
      }
    }

    const params: any = {
      trackedEntityType: trackedEntityTypeId,
      filter: `${attributeId}:like:${searchValue}`,
      ouMode: "DESCENDANTS",
      fields: "trackedEntity,attributes[attribute,value,displayName]",
    };

    if (orgUnitId) {
      params.orgUnit = orgUnitId;
    }

    return dhis2Client.get("/tracker/trackedEntities", { params });
  }

  /**
   * Get metadata for the current configuration
   */
  async getMetadata() {
    const trackedEntityType = await metadataService.getTrackedEntityType(
      this.config.trackedEntityTypeName || ""
    );
    const program = this.config.programName
      ? await metadataService.getProgram(this.config.programName)
      : undefined;

    return {
      trackedEntityType,
      program,
      attributeMapping: this.config.attributeMapping,
    };
  }
}

// Export singleton instance
export const patientService = new PatientService();

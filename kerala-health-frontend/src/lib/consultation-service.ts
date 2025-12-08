import { dhis2Client } from "./dhis-client";

// Consultation Program Stage Configuration
const PROGRAM_ID = "gE5K8DuvhrZ"; // Kerala OPD v1
const PROGRAM_STAGE_ID = "h12ufROq8Ps"; // Consultation
const DEFAULT_ORG_UNIT_ID = "NY3ky9hMSXP"; // Kerala State

// Data Element IDs for Consultation
const DATA_ELEMENT_IDS = {
  chiefComplaint: "LMp5qcaStUB",
  diagnosis: "f60FDZuH3oj",
  doctorNotes: "yTFv4Y09q27",
  systolicBP: "VYg3HV3RJ0A",
};

export interface ConsultationData {
  reportDate: string; // yyyy-MM-dd
  chiefComplaint: string;
  diagnosis: string;
  doctorNotes: string;
  systolicBP: string;
}

export class ConsultationService {
  /**
   * Create a new consultation event for a patient
   */
  async createConsultation(
    trackedEntityId: string,
    enrollmentId: string,
    consultationData: ConsultationData,
    orgUnitId: string = DEFAULT_ORG_UNIT_ID
  ): Promise<any> {
    // Build data values array
    const dataValues = [
      {
        dataElement: DATA_ELEMENT_IDS.chiefComplaint,
        value: consultationData.chiefComplaint,
      },
      {
        dataElement: DATA_ELEMENT_IDS.diagnosis,
        value: consultationData.diagnosis,
      },
      {
        dataElement: DATA_ELEMENT_IDS.doctorNotes,
        value: consultationData.doctorNotes,
      },
      {
        dataElement: DATA_ELEMENT_IDS.systolicBP,
        value: consultationData.systolicBP,
      },
    ];

    // Create event
    const payload = {
      events: [
        {
          program: PROGRAM_ID,
          programStage: PROGRAM_STAGE_ID,
          enrollment: enrollmentId,
          trackedEntity: trackedEntityId,
          orgUnit: orgUnitId,
          occurredAt: consultationData.reportDate,
          status: "COMPLETED",
          dataValues,
        },
      ],
    };

    console.log(
      "[Consultation] Creating consultation with payload:",
      JSON.stringify(payload, null, 2)
    );

    try {
      const response = await dhis2Client.post("/tracker", payload);
      console.log(
        "[Consultation] Consultation created successfully:",
        JSON.stringify(response, null, 2)
      );
      return response;
    } catch (error: any) {
      console.error("[Consultation] Error creating consultation:", error);
      throw new Error(
        error.response?.data?.message ||
          error.message ||
          "Failed to create consultation"
      );
    }
  }

  /**
   * Get all consultations for a patient
   */
  async getConsultations(
    trackedEntityId: string,
    params?: {
      page?: number;
      pageSize?: number;
    }
  ): Promise<any> {
    const queryParams: any = {
      trackedEntity: trackedEntityId,
      program: PROGRAM_ID,
      programStage: PROGRAM_STAGE_ID,
      fields:
        "event,trackedEntity,enrollment,occurredAt,status,dataValues[dataElement,value]",
      order: "occurredAt:desc",
      page: params?.page || 1,
      pageSize: params?.pageSize || 50,
    };

    return dhis2Client.get("/tracker/events", { params: queryParams });
  }

  /**
   * Get a single consultation by event ID
   */
  async getConsultationById(eventId: string): Promise<any> {
    return dhis2Client.get(`/tracker/events/${eventId}`, {
      params: {
        fields: "*",
      },
    });
  }

  /**
   * Update a consultation event
   */
  async updateConsultation(
    eventId: string,
    consultationData: Partial<ConsultationData>
  ): Promise<any> {
    const dataValues = [];

    if (consultationData.chiefComplaint !== undefined) {
      dataValues.push({
        dataElement: DATA_ELEMENT_IDS.chiefComplaint,
        value: consultationData.chiefComplaint,
      });
    }

    if (consultationData.diagnosis !== undefined) {
      dataValues.push({
        dataElement: DATA_ELEMENT_IDS.diagnosis,
        value: consultationData.diagnosis,
      });
    }

    if (consultationData.doctorNotes !== undefined) {
      dataValues.push({
        dataElement: DATA_ELEMENT_IDS.doctorNotes,
        value: consultationData.doctorNotes,
      });
    }

    if (consultationData.systolicBP !== undefined) {
      dataValues.push({
        dataElement: DATA_ELEMENT_IDS.systolicBP,
        value: consultationData.systolicBP,
      });
    }

    const payload = {
      events: [
        {
          event: eventId,
          dataValues,
        },
      ],
    };

    return dhis2Client.put("/tracker", payload);
  }

  /**
   * Delete a consultation event
   */
  async deleteConsultation(eventId: string): Promise<any> {
    return dhis2Client.delete(`/tracker/events/${eventId}`);
  }
}

export const consultationService = new ConsultationService();

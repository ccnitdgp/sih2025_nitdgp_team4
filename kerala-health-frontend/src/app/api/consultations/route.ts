import { NextRequest, NextResponse } from "next/server";
import {
  consultationService,
  ConsultationData,
} from "@/lib/consultation-service";

/**
 * POST /api/consultations
 * Create a new consultation event
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { trackedEntityId, enrollmentId, consultationData, orgUnitId } = body;

    if (!trackedEntityId || !enrollmentId || !consultationData) {
      return NextResponse.json(
        {
          success: false,
          error: "Missing required fields: trackedEntityId, enrollmentId, consultationData",
        },
        { status: 400 }
      );
    }

    // Validate required consultation fields
    const requiredFields = [
      "reportDate",
      "chiefComplaint",
      "diagnosis",
      "doctorNotes",
      "systolicBP",
    ];

    for (const field of requiredFields) {
      if (!consultationData[field]) {
        return NextResponse.json(
          { success: false, error: `Missing required field: ${field}` },
          { status: 400 }
        );
      }
    }

    const result = await consultationService.createConsultation(
      trackedEntityId,
      enrollmentId,
      consultationData as ConsultationData,
      orgUnitId
    );

    return NextResponse.json({
      success: true,
      data: result,
      message: "Consultation recorded successfully",
    });
  } catch (error: any) {
    console.error("[API] Create consultation error:", error);
    return NextResponse.json(
      {
        success: false,
        error: error.message || "Failed to create consultation",
      },
      { status: 500 }
    );
  }
}

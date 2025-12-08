import { NextRequest, NextResponse } from "next/server";
import {
  keralaopdService,
  KeralaopdPatientData,
} from "@/lib/kerala-opd-service";

/**
 * GET /api/kerala-opd/patients
 * Fetch patients enrolled in Kerala OPD v1 program
 */
export async function GET(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams;
    const orgUnit = searchParams.get("orgUnit") || undefined;
    const trackedEntity = searchParams.get("trackedEntity") || undefined;
    const page = parseInt(searchParams.get("page") || "1");
    const pageSize = parseInt(searchParams.get("pageSize") || "50");

    // If trackedEntity is specified, get specific patient with enrollments
    if (trackedEntity) {
      const patient = await keralaopdService.getPatientWithEnrollments(
        trackedEntity
      );
      return NextResponse.json({ success: true, data: { instances: [patient] } });
    }

    const patients = await keralaopdService.getPatients({
      orgUnit,
      page,
      pageSize,
    });

    return NextResponse.json({ success: true, data: patients });
  } catch (error: any) {
    console.error("[API] Get Kerala OPD patients error:", error);
    return NextResponse.json(
      {
        success: false,
        error: error.message || "Failed to fetch patients",
      },
      { status: 500 }
    );
  }
}

/**
 * POST /api/kerala-opd/patients
 * Create a new patient in Kerala OPD v1 program
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { patientData, orgUnitId } = body;

    if (!patientData) {
      return NextResponse.json(
        { success: false, error: "Missing required field: patientData" },
        { status: 400 }
      );
    }

    // Validate required fields
    const requiredFields = [
      "enrollmentDate",
      "incidentDate",
      "firstName",
      "lastName",
      "medicalHistory",
      "phoneNumber",
    ];

    for (const field of requiredFields) {
      if (!patientData[field]) {
        return NextResponse.json(
          { success: false, error: `Missing required field: ${field}` },
          { status: 400 }
        );
      }
    }

    const result = await keralaopdService.createPatient(
      patientData as KeralaopdPatientData,
      orgUnitId
    );

    return NextResponse.json({
      success: true,
      data: result,
      message: "Patient registered successfully in Kerala OPD v1 program",
    });
  } catch (error: any) {
    console.error("[API] Create Kerala OPD patient error:", error);
    return NextResponse.json(
      {
        success: false,
        error: error.message || "Failed to create patient",
      },
      { status: 500 }
    );
  }
}

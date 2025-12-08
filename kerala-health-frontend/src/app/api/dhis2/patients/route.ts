import { NextRequest, NextResponse } from "next/server";
import { patientService, PatientFormData } from "@/lib/patient-service";

/**
 * GET /api/dhis2/patients
 * Fetch all patients with pagination and filtering
 */
export async function GET(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams;
    const orgUnit = searchParams.get("orgUnit") || undefined;
    const page = parseInt(searchParams.get("page") || "1");
    const pageSize = parseInt(searchParams.get("pageSize") || "50");
    const query = searchParams.get("query") || undefined;

    const patients = await patientService.getPatients({
      orgUnit,
      page,
      pageSize,
      query,
    });

    return NextResponse.json({ success: true, data: patients });
  } catch (error: any) {
    console.error("[API] Get patients error:", error);
    return NextResponse.json(
      { success: false, error: error.message || "Failed to fetch patients" },
      { status: 500 }
    );
  }
}

/**
 * POST /api/dhis2/patients
 * Create a new patient
 */
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { patientData, orgUnitId, config } = body;

    if (!patientData || !orgUnitId) {
      return NextResponse.json(
        { success: false, error: "Missing required fields: patientData, orgUnitId" },
        { status: 400 }
      );
    }

    // Apply custom configuration if provided
    if (config) {
      patientService.setConfig(config);
    }

    const result = await patientService.createPatient(
      patientData as PatientFormData,
      orgUnitId
    );

    return NextResponse.json({
      success: true,
      data: result,
      message: "Patient created successfully",
    });
  } catch (error: any) {
    console.error("[API] Create patient error:", error);
    return NextResponse.json(
      { success: false, error: error.message || "Failed to create patient" },
      { status: 500 }
    );
  }
}

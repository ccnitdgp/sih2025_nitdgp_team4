import { NextRequest, NextResponse } from "next/server";
import { patientService, PatientFormData } from "@/lib/patient-service";

/**
 * GET /api/dhis2/patients/[id]
 * Fetch a single patient by ID
 */
export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
    const patient = await patientService.getPatientById(id);

    return NextResponse.json({ success: true, data: patient });
  } catch (error: any) {
    console.error("[API] Get patient error:", error);
    return NextResponse.json(
      { success: false, error: error.message || "Failed to fetch patient" },
      { status: 500 }
    );
  }
}

/**
 * PUT /api/dhis2/patients/[id]
 * Update a patient
 */
export async function PUT(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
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

    const result = await patientService.updatePatient(
      id,
      patientData as Partial<PatientFormData>,
      orgUnitId
    );

    return NextResponse.json({
      success: true,
      data: result,
      message: "Patient updated successfully",
    });
  } catch (error: any) {
    console.error("[API] Update patient error:", error);
    return NextResponse.json(
      { success: false, error: error.message || "Failed to update patient" },
      { status: 500 }
    );
  }
}

/**
 * DELETE /api/dhis2/patients/[id]
 * Delete a patient
 */
export async function DELETE(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await params;
    await patientService.deletePatient(id);

    return NextResponse.json({
      success: true,
      message: "Patient deleted successfully",
    });
  } catch (error: any) {
    console.error("[API] Delete patient error:", error);
    return NextResponse.json(
      { success: false, error: error.message || "Failed to delete patient" },
      { status: 500 }
    );
  }
}

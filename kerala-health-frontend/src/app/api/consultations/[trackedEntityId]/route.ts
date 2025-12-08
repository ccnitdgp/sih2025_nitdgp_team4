import { NextRequest, NextResponse } from "next/server";
import { consultationService } from "@/lib/consultation-service";

/**
 * GET /api/consultations/[trackedEntityId]
 * Get all consultations for a specific patient
 */
export async function GET(
  request: NextRequest,
  { params }: { params: { trackedEntityId: string } }
) {
  try {
    const { trackedEntityId } = params;
    const searchParams = request.nextUrl.searchParams;
    const page = parseInt(searchParams.get("page") || "1");
    const pageSize = parseInt(searchParams.get("pageSize") || "50");

    const consultations = await consultationService.getConsultations(
      trackedEntityId,
      {
        page,
        pageSize,
      }
    );

    return NextResponse.json({ success: true, data: consultations });
  } catch (error: any) {
    console.error("[API] Get consultations error:", error);
    return NextResponse.json(
      {
        success: false,
        error: error.message || "Failed to fetch consultations",
      },
      { status: 500 }
    );
  }
}

import { NextRequest, NextResponse } from "next/server";
import { orgUnitService } from "@/lib/org-unit-service";
import { metadataService } from "@/lib/metadata-service";

/**
 * GET /api/dhis2/org-units
 * Fetch organization units with filtering
 */
export async function GET(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams;
    const level = searchParams.get("level");
    const parentId = searchParams.get("parentId");
    const query = searchParams.get("query");

    // If query parameter is provided, search by name
    if (query) {
      const results = await orgUnitService.searchOrganizationUnits(query);
      return NextResponse.json({ success: true, data: results });
    }

    // If level parameter is provided, get by level
    if (level) {
      const levelNum = parseInt(level);
      const units = await metadataService.getOrganisationUnitsByLevel(levelNum);
      return NextResponse.json({ success: true, data: units });
    }

    // If parentId is provided, get children
    if (parentId) {
      const children = await orgUnitService.getChildren(parentId);
      return NextResponse.json({ success: true, data: children });
    }

    // Default: get all organization units
    const allUnits = await orgUnitService.getAllOrganizationUnits();
    return NextResponse.json({ success: true, data: allUnits });
  } catch (error: any) {
    console.error("[API] Get org units error:", error);
    return NextResponse.json(
      {
        success: false,
        error: error.message || "Failed to fetch organization units",
      },
      { status: 500 }
    );
  }
}

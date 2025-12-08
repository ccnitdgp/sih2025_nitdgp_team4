import { NextRequest, NextResponse } from "next/server";
import { metadataService } from "@/lib/metadata-service";

/**
 * GET /api/dhis2/metadata
 * Fetch all DHIS2 metadata or specific metadata by type
 */
export async function GET(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams;
    const type = searchParams.get("type");
    const forceRefresh = searchParams.get("refresh") === "true";

    if (type === "trackedEntityTypes") {
      const data = await metadataService.getAllTrackedEntityTypes();
      return NextResponse.json({ success: true, data });
    }

    if (type === "programs") {
      const data = await metadataService.getAllPrograms();
      return NextResponse.json({ success: true, data });
    }

    if (type === "organisationUnits") {
      const data = await metadataService.getAllOrganisationUnits();
      return NextResponse.json({ success: true, data });
    }

    // Get all metadata
    const metadata = await metadataService.getMetadata(forceRefresh);

    // Convert Maps to arrays for JSON serialization
    const response = {
      trackedEntityTypes: await metadataService.getAllTrackedEntityTypes(),
      programs: await metadataService.getAllPrograms(),
      organisationUnits: await metadataService.getAllOrganisationUnits(),
      lastUpdated: metadata.lastUpdated,
    };

    return NextResponse.json({ success: true, data: response });
  } catch (error: any) {
    console.error("[API] Metadata error:", error);
    return NextResponse.json(
      { success: false, error: error.message || "Failed to fetch metadata" },
      { status: 500 }
    );
  }
}

/**
 * POST /api/dhis2/metadata/refresh
 * Force refresh metadata cache
 */
export async function POST() {
  try {
    metadataService.clearCache();
    const metadata = await metadataService.getMetadata(true);

    return NextResponse.json({
      success: true,
      message: "Metadata cache refreshed",
      lastUpdated: metadata.lastUpdated,
    });
  } catch (error: any) {
    console.error("[API] Metadata refresh error:", error);
    return NextResponse.json(
      {
        success: false,
        error: error.message || "Failed to refresh metadata",
      },
      { status: 500 }
    );
  }
}

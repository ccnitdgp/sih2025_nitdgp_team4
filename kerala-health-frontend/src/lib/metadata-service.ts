import { dhis2Client } from "./dhis-client";
import {
  TrackedEntityType,
  Program,
  OrganisationUnit,
  MetadataCache,
  DHIS2Metadata,
  TrackedEntityAttributeRef,
} from "./dhis-types";

/**
 * Dynamic Metadata Service for DHIS2
 * Fetches and caches metadata dynamically from DHIS2 instance
 */
class MetadataService {
  private cache: MetadataCache | null = null;
  private cacheExpiry: number = 1000 * 60 * 60; // 1 hour cache

  /**
   * Check if cache is valid
   */
  private isCacheValid(): boolean {
    if (!this.cache) return false;
    const now = new Date();
    const timeSinceUpdate = now.getTime() - this.cache.lastUpdated.getTime();
    return timeSinceUpdate < this.cacheExpiry;
  }

  /**
   * Fetch all metadata from DHIS2
   */
  async fetchMetadata(): Promise<DHIS2Metadata> {
    console.log("[MetadataService] Fetching metadata from DHIS2...");

    const [trackedEntityTypes, programs, organisationUnits] = await Promise.all(
      [
        this.fetchTrackedEntityTypes(),
        this.fetchPrograms(),
        this.fetchOrganisationUnits(),
      ]
    );

    return {
      trackedEntityTypes,
      programs,
      organisationUnits,
    };
  }

  /**
   * Fetch tracked entity types with their attributes
   */
  private async fetchTrackedEntityTypes(): Promise<TrackedEntityType[]> {
    const response = await dhis2Client.get<{
      trackedEntityTypes: TrackedEntityType[];
    }>("/trackedEntityTypes.json", {
      params: {
        fields:
          "id,displayName,trackedEntityTypeAttributes[id,displayName,mandatory,searchable,trackedEntityAttribute[id,displayName,valueType,unique,generated]]",
        paging: false,
      },
    });

    return response.trackedEntityTypes || [];
  }

  /**
   * Fetch all programs
   */
  private async fetchPrograms(): Promise<Program[]> {
    const response = await dhis2Client.get<{ programs: Program[] }>(
      "/programs.json",
      {
        params: {
          fields:
            "id,displayName,programType,trackedEntityType[id,displayName],programStages[id,displayName,programStageDataElements[id,displayName,dataElement[id,displayName,valueType]]]",
          paging: false,
        },
      }
    );

    return response.programs || [];
  }

  /**
   * Fetch all organisation units
   */
  private async fetchOrganisationUnits(): Promise<OrganisationUnit[]> {
    const response = await dhis2Client.get<{
      organisationUnits: OrganisationUnit[];
    }>("/organisationUnits.json", {
      params: {
        fields: "id,displayName,level,path,parent[id,displayName]",
        paging: false,
      },
    });

    return response.organisationUnits || [];
  }

  /**
   * Build and update cache
   */
  private buildCache(metadata: DHIS2Metadata): MetadataCache {
    const trackedEntityTypes = new Map<string, TrackedEntityType>();
    const programs = new Map<string, Program>();
    const organisationUnits = new Map<string, OrganisationUnit>();
    const attributesByName = new Map<string, TrackedEntityAttributeRef>();

    // Build tracked entity types map
    metadata.trackedEntityTypes.forEach((type) => {
      trackedEntityTypes.set(type.id, type);
      trackedEntityTypes.set(
        type.displayName.toLowerCase().replace(/\s+/g, "_"),
        type
      );

      // Map attributes by name for easy lookup
      type.trackedEntityTypeAttributes?.forEach((attr) => {
        const attrName = attr.trackedEntityAttribute.displayName
          .toLowerCase()
          .replace(/\s+/g, "_");
        attributesByName.set(attrName, attr.trackedEntityAttribute);
        attributesByName.set(
          attr.trackedEntityAttribute.id,
          attr.trackedEntityAttribute
        );
      });
    });

    // Build programs map
    metadata.programs.forEach((program) => {
      programs.set(program.id, program);
      programs.set(
        program.displayName.toLowerCase().replace(/\s+/g, "_"),
        program
      );
    });

    // Build organisation units map
    metadata.organisationUnits.forEach((orgUnit) => {
      organisationUnits.set(orgUnit.id, orgUnit);
      organisationUnits.set(
        orgUnit.displayName.toLowerCase().replace(/\s+/g, "_"),
        orgUnit
      );
    });

    return {
      trackedEntityTypes,
      programs,
      organisationUnits,
      attributesByName,
      lastUpdated: new Date(),
    };
  }

  /**
   * Get metadata (from cache or fetch)
   */
  async getMetadata(forceRefresh = false): Promise<MetadataCache> {
    if (!forceRefresh && this.isCacheValid() && this.cache) {
      console.log("[MetadataService] Using cached metadata");
      return this.cache;
    }

    console.log("[MetadataService] Refreshing metadata cache");
    const metadata = await this.fetchMetadata();
    this.cache = this.buildCache(metadata);
    return this.cache;
  }

  /**
   * Get tracked entity type by ID or name
   */
  async getTrackedEntityType(
    idOrName: string
  ): Promise<TrackedEntityType | undefined> {
    const cache = await this.getMetadata();
    return cache.trackedEntityTypes.get(
      idOrName.toLowerCase().replace(/\s+/g, "_")
    );
  }

  /**
   * Get program by ID or name
   */
  async getProgram(idOrName: string): Promise<Program | undefined> {
    const cache = await this.getMetadata();
    return cache.programs.get(idOrName.toLowerCase().replace(/\s+/g, "_"));
  }

  /**
   * Get organisation unit by ID or name
   */
  async getOrganisationUnit(
    idOrName: string
  ): Promise<OrganisationUnit | undefined> {
    const cache = await this.getMetadata();
    return cache.organisationUnits.get(
      idOrName.toLowerCase().replace(/\s+/g, "_")
    );
  }

  /**
   * Get attribute by name or ID
   */
  async getAttribute(
    nameOrId: string
  ): Promise<TrackedEntityAttributeRef | undefined> {
    const cache = await this.getMetadata();
    return cache.attributesByName.get(
      nameOrId.toLowerCase().replace(/\s+/g, "_")
    );
  }

  /**
   * Get all tracked entity types
   */
  async getAllTrackedEntityTypes(): Promise<TrackedEntityType[]> {
    const cache = await this.getMetadata();
    return Array.from(cache.trackedEntityTypes.values()).filter(
      (type) => !type.id.includes("_") // Filter out name-based keys
    );
  }

  /**
   * Get all programs
   */
  async getAllPrograms(): Promise<Program[]> {
    const cache = await this.getMetadata();
    return Array.from(cache.programs.values()).filter(
      (program) => !program.id.includes("_") // Filter out name-based keys
    );
  }

  /**
   * Get all organisation units
   */
  async getAllOrganisationUnits(): Promise<OrganisationUnit[]> {
    const cache = await this.getMetadata();
    return Array.from(cache.organisationUnits.values()).filter(
      (unit) => !unit.id.includes("_") // Filter out name-based keys
    );
  }

  /**
   * Get organisation units by level
   */
  async getOrganisationUnitsByLevel(level: number): Promise<OrganisationUnit[]> {
    const cache = await this.getMetadata();
    return Array.from(cache.organisationUnits.values()).filter(
      (unit) => unit.level === level && unit.id.length === 11 // DHIS2 IDs are 11 chars
    );
  }

  /**
   * Search attributes by pattern
   */
  async searchAttributes(pattern: string): Promise<TrackedEntityAttributeRef[]> {
    const cache = await this.getMetadata();
    const searchPattern = pattern.toLowerCase();
    return Array.from(cache.attributesByName.values()).filter(
      (attr) =>
        attr.displayName.toLowerCase().includes(searchPattern) &&
        attr.id.length === 11 // Filter duplicates
    );
  }

  /**
   * Clear cache
   */
  clearCache(): void {
    this.cache = null;
    console.log("[MetadataService] Cache cleared");
  }

  /**
   * Set cache expiry time (in milliseconds)
   */
  setCacheExpiry(ms: number): void {
    this.cacheExpiry = ms;
  }
}

// Export singleton instance
export const metadataService = new MetadataService();

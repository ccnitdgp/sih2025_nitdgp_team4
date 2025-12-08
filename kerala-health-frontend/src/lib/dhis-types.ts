// DHIS2 Metadata Types

export interface TrackedEntityType {
  id: string;
  displayName: string;
  trackedEntityTypeAttributes?: TrackedEntityTypeAttribute[];
}

export interface TrackedEntityTypeAttribute {
  id: string;
  displayName: string;
  trackedEntityAttribute: TrackedEntityAttributeRef;
  mandatory: boolean;
  searchable: boolean;
}

export interface TrackedEntityAttributeRef {
  id: string;
  displayName: string;
  valueType: string;
  unique?: boolean;
  generated?: boolean;
}

export interface Program {
  id: string;
  displayName: string;
  programType: string;
  trackedEntityType?: {
    id: string;
    displayName: string;
  };
  programStages?: ProgramStage[];
}

export interface ProgramStage {
  id: string;
  displayName: string;
  programStageDataElements?: ProgramStageDataElement[];
}

export interface ProgramStageDataElement {
  id: string;
  displayName: string;
  dataElement: {
    id: string;
    displayName: string;
    valueType: string;
  };
}

export interface OrganisationUnit {
  id: string;
  displayName: string;
  level: number;
  path: string;
  parent?: {
    id: string;
    displayName: string;
  };
  children?: OrganisationUnit[];
}

export interface MetadataCache {
  trackedEntityTypes: Map<string, TrackedEntityType>;
  programs: Map<string, Program>;
  organisationUnits: Map<string, OrganisationUnit>;
  attributesByName: Map<string, TrackedEntityAttributeRef>;
  lastUpdated: Date;
}

export interface DHIS2Metadata {
  trackedEntityTypes: TrackedEntityType[];
  programs: Program[];
  organisationUnits: OrganisationUnit[];
}

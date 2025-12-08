"use client";

import { useState } from "react";
import {
  usePatients,
  useCreatePatient,
  useDeletePatient,
  useDistricts,
} from "@/hooks/use-dhis2";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";

export function ExamplePatientList() {
  const [page, setPage] = useState(1);
  const [searchQuery, setSearchQuery] = useState("");

  // Fetch patients with pagination
  const {
    data: patientsData,
    isLoading,
    error,
  } = usePatients({
    page,
    pageSize: 20,
    query: searchQuery,
  });

  // Fetch districts for the form
  const { data: districtsData } = useDistricts();

  // Mutations
  const createPatient = useCreatePatient();
  const deletePatient = useDeletePatient();

  // Example: Create a new patient
  const handleCreatePatient = async () => {
    try {
      const result = await createPatient.mutateAsync({
        patientData: {
          firstName: "John",
          lastName: "Doe",
          dateOfBirth: "1990-01-01",
          gender: "Male",
          phoneNumber: "1234567890",
          district: "Thiruvananthapuram",
        },
        orgUnitId: districtsData?.data?.organisationUnits?.[0]?.id || "",
      });

      if (result.success) {
        alert("Patient created successfully!");
      }
    } catch (error) {
      console.error("Failed to create patient:", error);
      alert("Failed to create patient");
    }
  };

  // Example: Delete a patient
  const handleDeletePatient = async (patientId: string) => {
    if (!confirm("Are you sure you want to delete this patient?")) return;

    try {
      await deletePatient.mutateAsync(patientId);
      alert("Patient deleted successfully!");
    } catch (error) {
      console.error("Failed to delete patient:", error);
      alert("Failed to delete patient");
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-8">
        <p>Loading patients...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center p-8 text-red-600">
        <p>Error loading patients: {error.message}</p>
      </div>
    );
  }

  const patients = patientsData?.data?.instances || [];

  return (
    <div className="space-y-4 p-4">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Patient List (Dynamic DHIS2)</h2>
        <Button
          onClick={handleCreatePatient}
          disabled={createPatient.isPending}
        >
          {createPatient.isPending ? "Creating..." : "Create Test Patient"}
        </Button>
      </div>

      <div className="flex items-center gap-4">
        <Input
          placeholder="Search patients..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="max-w-sm"
        />
        <Badge variant="outline">
          Total: {patientsData?.data?.pager?.total || 0}
        </Badge>
      </div>

      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>ID</TableHead>
              <TableHead>Attributes</TableHead>
              <TableHead>Organization Unit</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {patients.length === 0 ? (
              <TableRow>
                <TableCell colSpan={4} className="text-center">
                  No patients found
                </TableCell>
              </TableRow>
            ) : (
              patients.map((patient: any) => (
                <TableRow key={patient.trackedEntity}>
                  <TableCell className="font-mono text-sm">
                    {patient.trackedEntity}
                  </TableCell>
                  <TableCell>
                    {patient.attributes?.map((attr: any) => (
                      <div key={attr.attribute} className="text-sm">
                        <span className="font-medium">{attr.displayName}:</span>{" "}
                        {attr.value}
                      </div>
                    ))}
                  </TableCell>
                  <TableCell>{patient.orgUnit}</TableCell>
                  <TableCell>
                    <Button
                      variant="destructive"
                      size="sm"
                      onClick={() => handleDeletePatient(patient.trackedEntity)}
                      disabled={deletePatient.isPending}
                    >
                      Delete
                    </Button>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <div className="flex items-center justify-between">
        <Button
          variant="outline"
          onClick={() => setPage((p) => Math.max(1, p - 1))}
          disabled={page === 1}
        >
          Previous
        </Button>
        <span>
          Page {page} of {patientsData?.data?.pager?.pageCount || 1}
        </span>
        <Button
          variant="outline"
          onClick={() => setPage((p) => p + 1)}
          disabled={page >= (patientsData?.data?.pager?.pageCount || 1)}
        >
          Next
        </Button>
      </div>

      <div className="rounded-lg bg-gray-50 p-4 text-sm">
        <h3 className="font-semibold mb-2">Using Dynamic DHIS2 Integration:</h3>
        <ul className="list-disc list-inside space-y-1 text-gray-700">
          <li>All data is fetched dynamically from your DHIS2 instance</li>
          <li>No hardcoded IDs - attribute mapping is done by name</li>
          <li>Metadata is cached for performance</li>
          <li>Works with any DHIS2 configuration</li>
        </ul>
      </div>
    </div>
  );
}

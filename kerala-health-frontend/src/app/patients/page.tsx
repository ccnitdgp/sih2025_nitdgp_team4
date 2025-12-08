"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Loader2, Plus, RefreshCw } from "lucide-react";
import { useToast } from "@/components/ui/use-toast";

interface Patient {
  trackedEntity: string;
  createdAt: string;
  attributes: {
    attribute: string;
    displayName: string;
    value: string;
  }[];
}

export default function PatientsListPage() {
  const router = useRouter();
  const { toast } = useToast();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const fetchPatients = async (showRefreshIndicator = false) => {
    try {
      if (showRefreshIndicator) {
        setIsRefreshing(true);
      } else {
        setIsLoading(true);
      }

      const response = await fetch("/api/kerala-opd/patients?pageSize=100");

      if (!response.ok) {
        throw new Error("Failed to fetch patients");
      }

      const result = await response.json();
      setPatients(result.data?.instances || []);
    } catch (error: any) {
      console.error("Error fetching patients:", error);
      toast({
        title: "Error",
        description: error.message || "Failed to load patients",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    fetchPatients();
  }, []);

  const getAttributeValue = (patient: Patient, displayName: string): string => {
    const attr = patient.attributes.find((a) => a.displayName === displayName);
    return attr?.value || "N/A";
  };

  const formatDate = (dateString: string): string => {
    try {
      return new Date(dateString).toLocaleDateString("en-IN", {
        year: "numeric",
        month: "short",
        day: "numeric",
      });
    } catch {
      return "N/A";
    }
  };

  if (isLoading) {
    return (
      <div className="container mx-auto py-10">
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin" />
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto py-10">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-4xl font-bold tracking-tight">
            Registered Patients
          </h1>
          <p className="text-muted-foreground mt-2">
            Kerala OPD v1 - {patients.length} patient(s) registered
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => fetchPatients(true)}
            disabled={isRefreshing}
          >
            {isRefreshing ? (
              <Loader2 className="h-4 w-4 animate-spin mr-2" />
            ) : (
              <RefreshCw className="h-4 w-4 mr-2" />
            )}
            Refresh
          </Button>
          <Button onClick={() => router.push("/")}>
            <Plus className="h-4 w-4 mr-2" />
            Register New Patient
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Patient Records</CardTitle>
          <CardDescription>
            All patients enrolled in the Kerala OPD v1 program
          </CardDescription>
        </CardHeader>
        <CardContent>
          {patients.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-muted-foreground mb-4">
                No patients registered yet
              </p>
              <Button onClick={() => router.push("/")}>
                Register First Patient
              </Button>
            </div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>UMID</TableHead>
                    <TableHead>First Name</TableHead>
                    <TableHead>Last Name</TableHead>
                    <TableHead>Phone Number</TableHead>
                    <TableHead>Aadhar Card</TableHead>
                    <TableHead>Registration Date</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {patients.map((patient) => (
                    <TableRow key={patient.trackedEntity}>
                      <TableCell className="font-medium">
                        {getAttributeValue(patient, "UMID ID") || (
                          <span className="text-muted-foreground italic">
                            Pending
                          </span>
                        )}
                      </TableCell>
                      <TableCell>
                        {getAttributeValue(patient, "First Name")}
                      </TableCell>
                      <TableCell>
                        {getAttributeValue(patient, "Last Name")}
                      </TableCell>
                      <TableCell>
                        {getAttributeValue(patient, "Phone Number")}
                      </TableCell>
                      <TableCell>
                        {getAttributeValue(patient, "Aadhar Card") || (
                          <span className="text-muted-foreground">-</span>
                        )}
                      </TableCell>
                      <TableCell>{formatDate(patient.createdAt)}</TableCell>
                      <TableCell>
                        <Link href={`/patients/${patient.trackedEntity}`}>
                          <Button variant="outline" size="sm">
                            View Details
                          </Button>
                        </Link>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

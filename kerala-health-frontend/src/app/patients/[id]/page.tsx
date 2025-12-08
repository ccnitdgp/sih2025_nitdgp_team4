"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { format } from "date-fns";
import {
  Calendar as CalendarIcon,
  Loader2,
  Plus,
  ArrowLeft,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Calendar } from "@/components/ui/calendar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useToast } from "@/components/ui/use-toast";
import { cn } from "@/lib/utils";

// Consultation form schema
const consultationSchema = z.object({
  reportDate: z.date({
    required_error: "Report date is required",
  }),
  chiefComplaint: z.string().min(5, "Chief complaint is required"),
  diagnosis: z.string().min(5, "Diagnosis is required"),
  doctorNotes: z.string().min(5, "Doctor notes are required"),
  systolicBP: z.string().regex(/^\d+$/, "Must be a valid number"),
});

type ConsultationFormValues = z.infer<typeof consultationSchema>;

interface PatientData {
  trackedEntity: string;
  attributes: {
    displayName: string;
    value: string;
  }[];
  enrollments: {
    enrollment: string;
    program: string;
  }[];
}

interface ConsultationEvent {
  event: string;
  occurredAt: string;
  dataValues: {
    dataElement: string;
    value: string;
  }[];
}

export default function PatientDetailsPage() {
  const params = useParams();
  const router = useRouter();
  const { toast } = useToast();
  const trackedEntityId = params.id as string;

  const [patient, setPatient] = useState<PatientData | null>(null);
  const [consultations, setConsultations] = useState<ConsultationEvent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showForm, setShowForm] = useState(false);

  const form = useForm<ConsultationFormValues>({
    resolver: zodResolver(consultationSchema),
    defaultValues: {
      reportDate: new Date(),
      chiefComplaint: "",
      diagnosis: "",
      doctorNotes: "",
      systolicBP: "",
    },
  });

  useEffect(() => {
    fetchPatientData();
    fetchConsultations();
  }, [trackedEntityId]);

  const fetchPatientData = async () => {
    try {
      const response = await fetch(
        `/api/kerala-opd/patients?trackedEntity=${trackedEntityId}`
      );
      const result = await response.json();
      if (result.success && result.data?.instances?.length > 0) {
        setPatient(result.data.instances[0]);
      }
    } catch (error) {
      console.error("Error fetching patient:", error);
      toast({
        title: "Error",
        description: "Failed to load patient data",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const fetchConsultations = async () => {
    try {
      const response = await fetch(`/api/consultations/${trackedEntityId}`);
      const result = await response.json();
      if (result.success) {
        setConsultations(result.data?.instances || []);
      }
    } catch (error) {
      console.error("Error fetching consultations:", error);
    }
  };

  const onSubmit = async (values: ConsultationFormValues) => {
    if (!patient || !patient.enrollments || patient.enrollments.length === 0) {
      toast({
        title: "Error",
        description: "Patient not enrolled in program",
        variant: "destructive",
      });
      return;
    }

    setIsSubmitting(true);

    try {
      const consultationData = {
        reportDate: format(values.reportDate, "yyyy-MM-dd"),
        chiefComplaint: values.chiefComplaint,
        diagnosis: values.diagnosis,
        doctorNotes: values.doctorNotes,
        systolicBP: values.systolicBP,
      };

      const response = await fetch("/api/consultations", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          trackedEntityId: patient.trackedEntity,
          enrollmentId: patient.enrollments[0].enrollment,
          consultationData,
          orgUnitId: "NY3ky9hMSXP",
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || "Failed to record consultation");
      }

      toast({
        title: "Success!",
        description: "Consultation recorded successfully",
      });

      // Reset form and refresh consultations
      form.reset({
        reportDate: new Date(),
        chiefComplaint: "",
        diagnosis: "",
        doctorNotes: "",
        systolicBP: "",
      });
      setShowForm(false);
      fetchConsultations();
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to record consultation",
        variant: "destructive",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const getAttributeValue = (displayName: string): string => {
    const attr = patient?.attributes.find((a) => a.displayName === displayName);
    return attr?.value || "N/A";
  };

  const getDataValue = (
    consultation: ConsultationEvent,
    dataElementId: string
  ): string => {
    const dataValue = consultation.dataValues.find(
      (dv) => dv.dataElement === dataElementId
    );
    return dataValue?.value || "N/A";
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

  if (!patient) {
    return (
      <div className="container mx-auto py-10">
        <div className="text-center">
          <p className="text-muted-foreground mb-4">Patient not found</p>
          <Button onClick={() => router.push("/patients")}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Patients
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto py-10">
      <Button
        variant="ghost"
        className="mb-4"
        onClick={() => router.push("/patients")}
      >
        <ArrowLeft className="mr-2 h-4 w-4" />
        Back to Patients
      </Button>

      {/* Patient Information */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Patient Information</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 md:grid-cols-3 gap-4">
          <div>
            <p className="text-sm text-muted-foreground">UMID</p>
            <p className="font-medium">
              {getAttributeValue("UMID ID") || (
                <span className="italic text-muted-foreground">Pending</span>
              )}
            </p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground">Name</p>
            <p className="font-medium">
              {getAttributeValue("First Name")} {getAttributeValue("Last Name")}
            </p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground">Phone Number</p>
            <p className="font-medium">{getAttributeValue("Phone Number")}</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground">Aadhar Card</p>
            <p className="font-medium">
              {getAttributeValue("Aadhar Card") || "-"}
            </p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground">Medical History</p>
            <p className="font-medium text-sm">
              {getAttributeValue("Medical History")}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Consultation History */}
      <Card className="mb-6">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Consultation History</CardTitle>
              <CardDescription>
                {consultations.length} consultation(s) recorded
              </CardDescription>
            </div>
            <Button onClick={() => setShowForm(!showForm)}>
              <Plus className="mr-2 h-4 w-4" />
              {showForm ? "Cancel" : "New Consultation"}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {showForm && (
            <Card className="mb-6 bg-muted/50">
              <CardHeader>
                <CardTitle>Record New Consultation</CardTitle>
              </CardHeader>
              <CardContent>
                <Form {...form}>
                  <form
                    onSubmit={form.handleSubmit(onSubmit)}
                    className="space-y-4"
                  >
                    <FormField
                      control={form.control}
                      name="reportDate"
                      render={({ field }) => (
                        <FormItem className="flex flex-col">
                          <FormLabel>Report Date *</FormLabel>
                          <Popover>
                            <PopoverTrigger asChild>
                              <FormControl>
                                <Button
                                  variant={"outline"}
                                  className={cn(
                                    "w-full pl-3 text-left font-normal",
                                    !field.value && "text-muted-foreground"
                                  )}
                                >
                                  {field.value ? (
                                    format(field.value, "PPP")
                                  ) : (
                                    <span>Pick a date</span>
                                  )}
                                  <CalendarIcon className="ml-auto h-4 w-4 opacity-50" />
                                </Button>
                              </FormControl>
                            </PopoverTrigger>
                            <PopoverContent className="w-auto p-0" align="start">
                              <Calendar
                                mode="single"
                                selected={field.value}
                                onSelect={field.onChange}
                                disabled={(date) => date > new Date()}
                                initialFocus
                              />
                            </PopoverContent>
                          </Popover>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="chiefComplaint"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Chief Complaint *</FormLabel>
                          <FormControl>
                            <Textarea
                              placeholder="Enter chief complaint"
                              className="min-h-[80px]"
                              {...field}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="diagnosis"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Diagnosis *</FormLabel>
                          <FormControl>
                            <Textarea
                              placeholder="Enter diagnosis"
                              className="min-h-[80px]"
                              {...field}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="doctorNotes"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Doctor Notes *</FormLabel>
                          <FormControl>
                            <Textarea
                              placeholder="Enter doctor notes"
                              className="min-h-[80px]"
                              {...field}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="systolicBP"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel>Systolic BP *</FormLabel>
                          <FormControl>
                            <Input
                              placeholder="Enter systolic blood pressure"
                              {...field}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <div className="flex justify-end space-x-4">
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => setShowForm(false)}
                        disabled={isSubmitting}
                      >
                        Cancel
                      </Button>
                      <Button type="submit" disabled={isSubmitting}>
                        {isSubmitting && (
                          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        )}
                        {isSubmitting ? "Recording..." : "Record Consultation"}
                      </Button>
                    </div>
                  </form>
                </Form>
              </CardContent>
            </Card>
          )}

          {consultations.length === 0 ? (
            <div className="text-center py-8">
              <p className="text-muted-foreground">
                No consultations recorded yet
              </p>
            </div>
          ) : (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Date</TableHead>
                    <TableHead>Chief Complaint</TableHead>
                    <TableHead>Diagnosis</TableHead>
                    <TableHead>Systolic BP</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {consultations.map((consultation) => (
                    <TableRow key={consultation.event}>
                      <TableCell>
                        {formatDate(consultation.occurredAt)}
                      </TableCell>
                      <TableCell>
                        {getDataValue(consultation, "LMp5qcaStUB")}
                      </TableCell>
                      <TableCell>
                        {getDataValue(consultation, "f60FDZuH3oj")}
                      </TableCell>
                      <TableCell>
                        {getDataValue(consultation, "VYg3HV3RJ0A")} mmHg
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

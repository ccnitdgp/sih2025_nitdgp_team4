"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { format } from "date-fns";
import { Calendar as CalendarIcon, Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import Link from "next/link";
import {
  Form,
  FormControl,
  FormDescription,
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
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useToast } from "@/components/ui/use-toast";
import { cn } from "@/lib/utils";

// Form validation schema matching Kerala OPD v1 program
const keralaopdFormSchema = z.object({
  enrollmentDate: z.date({
    required_error: "Enrollment date is required",
  }),
  incidentDate: z.date({
    required_error: "Incident date is required",
  }),
  aadharCard: z.string().optional().or(z.literal("")),
  athitiId: z.string().optional().or(z.literal("")),
  awazId: z.string().optional().or(z.literal("")),
  firstName: z.string().min(2, "First name is required"),
  lastName: z.string().min(2, "Last name is required"),
  medicalHistory: z.string().min(5, "Medical history is required"),
  phoneNumber: z
    .string()
    .regex(/^[0-9+\-\s()]+$/, "Invalid phone number format")
    .min(10, "Phone number is required"),
});

type KeralaopdFormValues = z.infer<typeof keralaopdFormSchema>;

interface KeralaopdPatientFormProps {
  orgUnitId?: string;
}

export function KeralaopdPatientForm({
  orgUnitId = "NY3ky9hMSXP",
}: KeralaopdPatientFormProps) {
  const router = useRouter();
  const { toast } = useToast();
  const [isSubmitting, setIsSubmitting] = useState(false);

  const form = useForm<KeralaopdFormValues>({
    resolver: zodResolver(keralaopdFormSchema),
    defaultValues: {
      enrollmentDate: new Date(),
      aadharCard: "",
      athitiId: "",
      awazId: "",
      firstName: "",
      lastName: "",
      medicalHistory: "",
      phoneNumber: "",
    },
  });

  const onSubmit = async (values: KeralaopdFormValues) => {
    setIsSubmitting(true);

    try {
      const patientData = {
        enrollmentDate: format(values.enrollmentDate, "yyyy-MM-dd"),
        incidentDate: format(values.incidentDate, "yyyy-MM-dd"),
        aadharCard: values.aadharCard,
        athitiId: values.athitiId,
        awazId: values.awazId,
        firstName: values.firstName,
        lastName: values.lastName,
        medicalHistory: values.medicalHistory,
        phoneNumber: values.phoneNumber,
      };

      // Call the Kerala OPD API route to create patient
      const response = await fetch("/api/kerala-opd/patients", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          patientData,
          orgUnitId,
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || "Failed to create patient");
      }

      const result = await response.json();

      // Extract UMID from response if available
      const umid = result.data?.umid;

      toast({
        title: "Success!",
        description: umid
          ? `Patient registered successfully. UMID: ${umid}. Redirecting...`
          : `Patient registered successfully. Redirecting to patient list...`,
      });

      // Redirect to patients list after a brief delay
      setTimeout(() => {
        router.push("/patients");
      }, 2000);
    } catch (error: any) {
      console.error("Error creating patient:", error);
      toast({
        title: "Error",
        description: error.message || "Failed to register patient",
        variant: "destructive",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Card className="w-full max-w-4xl mx-auto">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Kerala OPD Patient Registration</CardTitle>
            <CardDescription>
              Register a new patient in the Kerala OPD v1 program
            </CardDescription>
          </div>
          <Link href="/patients">
            <Button variant="outline">View All Patients</Button>
          </Link>
        </div>
      </CardHeader>
      <CardContent>
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
            {/* Enrollment Information */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Enrollment Information</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="enrollmentDate"
                  render={({ field }) => (
                    <FormItem className="flex flex-col">
                      <FormLabel>Enrollment Date *</FormLabel>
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
                  name="incidentDate"
                  render={({ field }) => (
                    <FormItem className="flex flex-col">
                      <FormLabel>Incident Date *</FormLabel>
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
              </div>
            </div>

            {/* Profile Information */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Profile</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <FormField
                  control={form.control}
                  name="aadharCard"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Aadhar Card</FormLabel>
                      <FormControl>
                        <Input placeholder="Enter Aadhar number" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="athitiId"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Athiti ID</FormLabel>
                      <FormControl>
                        <Input placeholder="Enter Athiti ID" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="awazId"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Awaz ID</FormLabel>
                      <FormControl>
                        <Input placeholder="Enter Awaz ID" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="firstName"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>First Name *</FormLabel>
                      <FormControl>
                        <Input placeholder="Enter first name" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="lastName"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Last Name *</FormLabel>
                      <FormControl>
                        <Input placeholder="Enter last name" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <FormField
                control={form.control}
                name="phoneNumber"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Phone Number *</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="Enter phone number"
                        type="tel"
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="medicalHistory"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Medical History *</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Enter patient's medical history"
                        className="min-h-[100px]"
                        {...field}
                      />
                    </FormControl>
                    <FormDescription>
                      Provide detailed medical history including past conditions,
                      surgeries, allergies, etc.
                    </FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="flex justify-end space-x-4">
              <Button
                type="button"
                variant="outline"
                onClick={() =>
                  form.reset({
                    enrollmentDate: new Date(),
                    aadharCard: "",
                    athitiId: "",
                    awazId: "",
                    firstName: "",
                    lastName: "",
                    medicalHistory: "",
                    phoneNumber: "",
                  })
                }
                disabled={isSubmitting}
              >
                Reset
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting && (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                )}
                {isSubmitting ? "Registering..." : "Register Patient"}
              </Button>
            </div>
          </form>
        </Form>
      </CardContent>
    </Card>
  );
}

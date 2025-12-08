import { KeralaopdPatientForm } from "@/components/kerala-opd-patient-form";

export default function PatientsPage() {
  return (
    <div className="container mx-auto py-10">
      <div className="mb-8">
        <h1 className="text-4xl font-bold tracking-tight">Kerala Health MIS</h1>
        <p className="text-muted-foreground mt-2">
          Kerala OPD v1 - Patient Management System
        </p>
      </div>

      <KeralaopdPatientForm />
    </div>
  );
}

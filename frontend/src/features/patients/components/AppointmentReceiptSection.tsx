import { useState } from "react";
import { CheckCircle2, Clock, Download, ExternalLink, FileText, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { patientsApi } from "../api";
import { useAppointmentReceipt } from "../hooks";
import { PortalInlineAlert, PortalSectionSkeleton } from "./PortalFeedback";

interface AppointmentReceiptSectionProps {
  appointmentId: string;
}

export function AppointmentReceiptSection({ appointmentId }: AppointmentReceiptSectionProps) {
  const { data, isLoading, isError, refetch } = useAppointmentReceipt(appointmentId);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [openingHtml, setOpeningHtml] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  if (isLoading) {
    return <PortalSectionSkeleton rows={2} />;
  }

  if (isError || !data) {
    return (
      <PortalInlineAlert
        variant="error"
        title="Could not load receipt details"
        message="Unable to fetch booking confirmation and payment receipt metadata."
        actionLabel="Retry"
        onAction={() => void refetch()}
      />
    );
  }

  const { booking_confirmation, payment_receipt, receipt_available, receipt_unavailable_reason } = data;

  const handleDownloadPdf = async () => {
    setDownloadError(null);
    setDownloadingPdf(true);
    try {
      await patientsApi.downloadAppointmentReceiptPdf(
        appointmentId,
        booking_confirmation.booking_reference
      );
    } catch {
      setDownloadError("Could not generate PDF download. Please try again.");
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleOpenHtml = async () => {
    setDownloadError(null);
    setOpeningHtml(true);
    try {
      await patientsApi.openAppointmentReceiptHtml(appointmentId);
    } catch {
      setDownloadError("Could not open printable view. Please allow popups and retry.");
    } finally {
      setOpeningHtml(false);
    }
  };

  return (
    <section
      id="receipt"
      className="rounded-2xl border border-border bg-card p-6 space-y-5"
    >
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border/60 pb-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <FileText className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-bold text-foreground">
              {receipt_available ? "Official Payment Receipt & Confirmation" : "Booking Confirmation Summary"}
            </h2>
          </div>
          <p className="text-xs text-muted-foreground">
            Generated securely on server from verified appointment and payment records.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleOpenHtml}
            disabled={openingHtml}
            className="gap-1.5"
          >
            {openingHtml ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ExternalLink className="h-3.5 w-3.5" />}
            Print View
          </Button>
          <Button
            type="button"
            size="sm"
            onClick={handleDownloadPdf}
            disabled={downloadingPdf}
            className="gap-1.5"
          >
            {downloadingPdf ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
            Download PDF
          </Button>
        </div>
      </div>

      {downloadError ? <PortalInlineAlert variant="error" message={downloadError} /> : null}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div className="rounded-xl border border-border/70 bg-muted/20 p-4 space-y-2">
          <p className="font-bold uppercase tracking-wider text-muted-foreground">Booking Summary</p>
          <div className="flex justify-between gap-2">
            <span className="text-muted-foreground">Booking Reference</span>
            <span className="font-mono font-semibold text-foreground">{booking_confirmation.booking_reference}</span>
          </div>
          <div className="flex justify-between gap-2">
            <span className="text-muted-foreground">Doctor</span>
            <span className="font-medium text-foreground">{booking_confirmation.doctor_name}</span>
          </div>
          <div className="flex justify-between gap-2">
            <span className="text-muted-foreground">Clinic / Branch</span>
            <span className="font-medium text-foreground text-right">{booking_confirmation.clinic_name}</span>
          </div>
          <div className="flex justify-between gap-2">
            <span className="text-muted-foreground">Schedule ({booking_confirmation.clinic_timezone})</span>
            <span className="font-medium text-foreground text-right">
              {booking_confirmation.appointment_date} • {booking_confirmation.appointment_time}
            </span>
          </div>
          <div className="flex justify-between gap-2">
            <span className="text-muted-foreground">Consultation Fee</span>
            <span className="font-semibold text-foreground">
              {booking_confirmation.currency} {booking_confirmation.consultation_fee}
            </span>
          </div>
        </div>

        {payment_receipt ? (
          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4 space-y-2">
            <div className="flex items-center justify-between">
              <p className="font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">
                Verified Payment Receipt
              </p>
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Receipt Number</span>
              <span className="font-mono font-semibold text-foreground">{payment_receipt.receipt_number}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Transaction Ref</span>
              <span className="font-mono text-foreground truncate max-w-[200px]">
                {payment_receipt.transaction_reference || "Recorded"}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Payment Method</span>
              <span className="font-medium text-foreground">
                {payment_receipt.payment_method} ({payment_receipt.gateway_name})
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Amount Paid</span>
              <span className="font-bold text-foreground">
                {payment_receipt.currency} {payment_receipt.amount_paid}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Payment Status</span>
              <span className="font-semibold text-emerald-700 dark:text-emerald-300">{payment_receipt.status}</span>
            </div>
            {payment_receipt.refund_message ? (
              <p className="text-[11px] text-amber-700 dark:text-amber-300 border-t border-border/50 pt-2">
                {payment_receipt.refund_message}
              </p>
            ) : null}
          </div>
        ) : (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 flex flex-col justify-center gap-2">
            <div className="flex items-center gap-2 text-amber-700 dark:text-amber-300 font-semibold">
              <Clock className="h-4 w-4 shrink-0" />
              <span>Official Payment Receipt Pending Verification</span>
            </div>
            <p className="text-muted-foreground leading-relaxed">
              {receipt_unavailable_reason ||
                "An official payment receipt is only issued once payment is completed and verified."}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}

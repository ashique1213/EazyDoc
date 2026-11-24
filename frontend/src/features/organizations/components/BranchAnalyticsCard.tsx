import React from "react";
import { TrendingUp, Calendar, CheckCircle2, XCircle, DollarSign } from "lucide-react";
import type { BranchAnalytics } from "../types";

interface BranchAnalyticsCardProps {
  analytics: BranchAnalytics;
}

export const BranchAnalyticsCard: React.FC<BranchAnalyticsCardProps> = ({ analytics }) => {
  return (
    <div className="space-y-6">
      {/* Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total Appointments */}
        <div className="bg-card p-5 rounded-xl border shadow-sm">
          <div className="flex items-center justify-between text-muted-foreground mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Total Bookings</span>
            <Calendar className="w-4 h-4 text-primary" />
          </div>
          <div className="text-2xl font-bold text-foreground">
            {analytics.appointments.total}
          </div>
          <div className="text-xs text-muted-foreground mt-1 flex items-center gap-1">
            <span className="text-emerald-500 font-medium">
              {analytics.appointments.confirmed}
            </span>{" "}
            confirmed & active
          </div>
        </div>

        {/* Completion Rate */}
        <div className="bg-card p-5 rounded-xl border shadow-sm">
          <div className="flex items-center justify-between text-muted-foreground mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Completion Rate</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-bold text-foreground">
            {analytics.appointments.completion_rate_pct}%
          </div>
          <div className="text-xs text-muted-foreground mt-1">
            {analytics.appointments.completed} consultations fulfilled
          </div>
        </div>

        {/* Cancellation Rate */}
        <div className="bg-card p-5 rounded-xl border shadow-sm">
          <div className="flex items-center justify-between text-muted-foreground mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Cancellation Rate</span>
            <XCircle className="w-4 h-4 text-rose-500" />
          </div>
          <div className="text-2xl font-bold text-foreground">
            {analytics.appointments.cancellation_rate_pct}%
          </div>
          <div className="text-xs text-muted-foreground mt-1">
            {analytics.appointments.cancelled} cancelled appointments
          </div>
        </div>

        {/* Capacity Utilization */}
        <div className="bg-card p-5 rounded-xl border shadow-sm">
          <div className="flex items-center justify-between text-muted-foreground mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Doctor Utilization</span>
            <TrendingUp className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="text-2xl font-bold text-foreground">
            {analytics.capacity.utilization_rate_pct}%
          </div>
          <div className="text-xs text-muted-foreground mt-1">
            {analytics.capacity.active_doctors} active doctors on duty
          </div>
        </div>
      </div>

      {/* Financial Breakdown */}
      <div className="bg-card p-6 rounded-xl border shadow-sm">
        <div className="flex items-center gap-2 pb-3 mb-4 border-b">
          <DollarSign className="w-5 h-5 text-emerald-500" />
          <h3 className="font-semibold text-base text-foreground">Branch Revenue Breakdown</h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-4 rounded-lg bg-accent/40 border">
            <span className="text-xs text-muted-foreground block mb-1">Gross Collections</span>
            <span className="text-xl font-bold text-foreground">
              ₹{analytics.financials.total_gross_revenue.toLocaleString()}
            </span>
          </div>

          <div className="p-4 rounded-lg bg-accent/40 border">
            <span className="text-xs text-muted-foreground block mb-1">Platform Commission</span>
            <span className="text-xl font-bold text-muted-foreground">
              ₹{analytics.financials.platform_commission.toLocaleString()}
            </span>
          </div>

          <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-700 dark:text-emerald-300">
            <span className="text-xs block mb-1 font-medium">Net Branch Revenue</span>
            <span className="text-xl font-bold">
              ₹{analytics.financials.net_clinic_revenue.toLocaleString()}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

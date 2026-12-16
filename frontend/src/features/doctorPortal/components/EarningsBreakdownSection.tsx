import React from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Building2, Calendar, TrendingUp } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { DoctorEarningsBreakdownResponse } from "../types";

export const EarningsBreakdownSection: React.FC<{
  breakdown: DoctorEarningsBreakdownResponse;
}> = ({ breakdown }) => {
  const chartData = breakdown.by_month
    .slice()
    .reverse()
    .map((m) => ({
      month: m.month,
      gross: Number(m.gross_value),
      estimated: Number(m.estimated_earnings),
    }));

  return (
    <div className="space-y-6">
      <Card className="rounded-2xl border shadow-xs">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <TrendingUp className="h-4 w-4 text-primary" />
            Monthly Consultation Value vs. Estimated Net Earnings (INR)
          </CardTitle>
          <CardDescription>
            Derived strictly from completed consultations and verified payment records.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {chartData.length === 0 ? (
            <p className="py-10 text-center text-xs text-muted-foreground">
              No completed consultations found in the selected period.
            </p>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                  <XAxis dataKey="month" fontSize={12} />
                  <YAxis fontSize={12} />
                  <Tooltip
                    formatter={(value) => [`₹${Number(value ?? 0).toFixed(2)}`, "Amount"]}
                  />
                  <Bar dataKey="gross" name="Gross Consultation Value" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="estimated" name="Estimated Share (Pending Settlement)" fill="#0d9488" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="rounded-2xl border shadow-xs">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Building2 className="h-4 w-4 text-primary" />
              Clinic-Level Breakdown
            </CardTitle>
          </CardHeader>
          <CardContent>
            {breakdown.by_clinic.length === 0 ? (
              <p className="text-xs text-muted-foreground">No clinic earnings data available.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b text-left text-muted-foreground">
                      <th className="py-2 pr-3">Clinic</th>
                      <th className="py-2 pr-3">Visits</th>
                      <th className="py-2 pr-3">Gross</th>
                      <th className="py-2 pr-3">Collected</th>
                      <th className="py-2">Est. Share</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {breakdown.by_clinic.map((row) => (
                      <tr key={row.clinic_id}>
                        <td className="py-2.5 pr-3 font-medium text-foreground">{row.clinic_name}</td>
                        <td className="py-2.5 pr-3">{row.consultations}</td>
                        <td className="py-2.5 pr-3">₹{row.gross_value}</td>
                        <td className="py-2.5 pr-3">₹{row.collected_amount}</td>
                        <td className="py-2.5 font-bold text-emerald-600 dark:text-emerald-400">
                          ₹{row.estimated_earnings}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Calendar className="h-4 w-4 text-primary" />
              Date-Wise Earnings
            </CardTitle>
          </CardHeader>
          <CardContent>
            {breakdown.by_date.length === 0 ? (
              <p className="text-xs text-muted-foreground">No date-wise consultation records.</p>
            ) : (
              <div className="overflow-x-auto max-h-80 overflow-y-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b text-left text-muted-foreground">
                      <th className="py-2 pr-3">Date</th>
                      <th className="py-2 pr-3">Visits</th>
                      <th className="py-2 pr-3">Gross</th>
                      <th className="py-2">Est. Share</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {breakdown.by_date.map((row) => (
                      <tr key={row.date}>
                        <td className="py-2.5 pr-3 font-mono">{row.date}</td>
                        <td className="py-2.5 pr-3">{row.consultations}</td>
                        <td className="py-2.5 pr-3">₹{row.gross_value}</td>
                        <td className="py-2.5 font-bold text-emerald-600 dark:text-emerald-400">
                          ₹{row.estimated_earnings}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

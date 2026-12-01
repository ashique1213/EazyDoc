import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Star, TrendingUp, MessageSquareReply, ShieldAlert } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { ReviewAnalyticsData } from "../types";

interface ReviewAnalyticsSectionProps {
  data: ReviewAnalyticsData | undefined;
  isLoading?: boolean;
  title?: string;
}

export const ReviewAnalyticsSection: React.FC<ReviewAnalyticsSectionProps> = ({
  data,
  isLoading = false,
  title = "Patient Reviews & Satisfaction Analytics",
}) => {
  if (isLoading) {
    return (
      <div className="grid gap-4 md:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-28 animate-pulse rounded-2xl border bg-muted" />
        ))}
      </div>
    );
  }

  if (!data) {
    return null;
  }

  const trendData = data.daily_trend.map((d) => ({
    date: d.date.slice(5),
    reviews: d.review_count,
    avgRating: d.average_rating,
  }));

  const distData = [...data.summary.rating_distribution]
    .sort((a, b) => a.stars - b.stars)
    .map((item) => ({
      label: `${item.stars}★`,
      count: item.count,
      percentage: item.percentage,
    }));

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold tracking-tight text-foreground">{title}</h2>
          <p className="text-xs text-muted-foreground">
            Metrics derived strictly from published verified reviews ({data.period.start_date} to {data.period.end_date})
          </p>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Average Rating
            </CardTitle>
            <Star className="h-4 w-4 fill-amber-400 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {data.summary.total_reviews > 0 ? data.summary.average_rating.toFixed(2) : "—"}
            </div>
            <p className="text-xs text-muted-foreground">Out of 5.00 stars</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Published Reviews
            </CardTitle>
            <TrendingUp className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">{data.summary.total_reviews}</div>
            <p className="text-xs text-muted-foreground">Verified bookings reviewed</p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Response Rate
            </CardTitle>
            <MessageSquareReply className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {data.summary.response_rate_pct.toFixed(1)}%
            </div>
            <p className="text-xs text-muted-foreground">
              {data.summary.responded_count} responded · {data.summary.awaiting_response_count} awaiting
            </p>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Moderation Queue
            </CardTitle>
            <ShieldAlert className="h-4 w-4 text-amber-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">
              {data.moderation.hidden + data.moderation.flagged + data.moderation.removed}
            </div>
            <p className="text-xs text-muted-foreground">
              {data.moderation.flagged} flagged · {data.moderation.hidden} hidden · {data.moderation.pending_reports} reports
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-bold">Reviews & Rating Over Time</CardTitle>
            <CardDescription className="text-xs">
              Daily published review volume and average rating trend
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[240px] w-full pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trendData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <defs>
                    <linearGradient id="reviewVolGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0284c7" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#0284c7" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="reviews"
                    name="Published Reviews"
                    stroke="#0284c7"
                    fill="url(#reviewVolGrad)"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-bold">Star Rating Distribution</CardTitle>
            <CardDescription className="text-xs">
              Breakdown of published reviews from 1★ to 5★
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[240px] w-full pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={distData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
                  <Tooltip />
                  <Bar dataKey="count" name="Reviews" fill="#f59e0b" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Doctor & Branch Comparison Tables */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="rounded-2xl border shadow-xs overflow-hidden">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-bold">Doctor Rating Comparison</CardTitle>
            <CardDescription className="text-xs">Published ratings and response rates by practitioner</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-muted/50 border-y text-muted-foreground uppercase text-[10px]">
                  <tr>
                    <th className="py-2.5 px-4">Doctor</th>
                    <th className="py-2.5 px-3 text-right">Avg Rating</th>
                    <th className="py-2.5 px-3 text-right">Reviews</th>
                    <th className="py-2.5 px-4 text-right">Response Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {data.doctor_comparisons.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="py-6 text-center text-muted-foreground">
                        No doctor reviews recorded in this period.
                      </td>
                    </tr>
                  ) : (
                    data.doctor_comparisons.map((d) => (
                      <tr key={d.doctor_id} className="hover:bg-muted/30">
                        <td className="py-2.5 px-4">
                          <div className="font-semibold text-foreground">Dr. {d.doctor_name}</div>
                          <div className="text-[10px] text-muted-foreground">{d.specialization}</div>
                        </td>
                        <td className="py-2.5 px-3 text-right font-bold text-amber-600">
                          {d.average_rating.toFixed(2)}★
                        </td>
                        <td className="py-2.5 px-3 text-right tabular-nums">{d.review_count}</td>
                        <td className="py-2.5 px-4 text-right tabular-nums">{d.response_rate_pct.toFixed(0)}%</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        <Card className="rounded-2xl border shadow-xs overflow-hidden">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-bold">Branch Rating Comparison</CardTitle>
            <CardDescription className="text-xs">Published ratings segmented per clinic branch</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-muted/50 border-y text-muted-foreground uppercase text-[10px]">
                  <tr>
                    <th className="py-2.5 px-4">Clinic Branch</th>
                    <th className="py-2.5 px-3 text-right">Avg Rating</th>
                    <th className="py-2.5 px-3 text-right">Reviews</th>
                    <th className="py-2.5 px-4 text-right">Response Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {data.branch_comparisons.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="py-6 text-center text-muted-foreground">
                        No branch reviews recorded in this period.
                      </td>
                    </tr>
                  ) : (
                    data.branch_comparisons.map((b) => (
                      <tr key={b.clinic_id} className="hover:bg-muted/30">
                        <td className="py-2.5 px-4">
                          <div className="font-semibold text-foreground">{b.clinic_name}</div>
                          <div className="text-[10px] text-muted-foreground">
                            {b.city} {b.branch_code ? `• ${b.branch_code}` : ""}
                          </div>
                        </td>
                        <td className="py-2.5 px-3 text-right font-bold text-amber-600">
                          {b.average_rating.toFixed(2)}★
                        </td>
                        <td className="py-2.5 px-3 text-right tabular-nums">{b.review_count}</td>
                        <td className="py-2.5 px-4 text-right tabular-nums">{b.response_rate_pct.toFixed(0)}%</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

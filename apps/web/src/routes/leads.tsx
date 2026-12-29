import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import {
  listLeads,
  startGmailDrafts,
  startLeadResearch,
  suppressLead,
  updateLead,
} from "@/api/generated/sdk.gen";
import type { LeadRead, ResponseStatus } from "@/api/generated/types.gen";
import { unwrap } from "@/api/unwrap";

const leadsQuery = {
  queryKey: ["leads"],
  queryFn: () =>
    unwrap(listLeads({ throwOnError: true, query: { limit: 100, offset: 0 } })),
};

const message = (error: unknown) =>
  error instanceof Error ? error.message : "The request failed.";

const Home = () => {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery(leadsQuery);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [batchSize, setBatchSize] = useState(25);
  const [countries, setCountries] = useState("");
  const [senderName, setSenderName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [contactInfo, setContactInfo] = useState("");

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["leads"] });

  const research = useMutation({
    mutationFn: () =>
      unwrap(
        startLeadResearch({
          throwOnError: true,
          body: {
            batch_size: batchSize,
            countries: countries
              .split(",")
              .map((country) => country.trim())
              .filter(Boolean),
          },
        }),
      ),
    onSuccess: invalidate,
  });

  const drafts = useMutation({
    mutationFn: () =>
      unwrap(
        startGmailDrafts({
          throwOnError: true,
          body: {
            lead_ids: [...selected],
            sender_name: senderName,
            company_name: companyName,
            contact_info: contactInfo,
          },
        }),
      ),
    onSuccess: invalidate,
  });

  const update = useMutation({
    mutationFn: ({ id, responseStatus }: { id: string; responseStatus: ResponseStatus }) =>
      unwrap(
        updateLead({
          throwOnError: true,
          path: { lead_id: id },
          body: { response_status: responseStatus },
        }),
      ),
    onSuccess: invalidate,
  });

  const suppress = useMutation({
    mutationFn: (lead: LeadRead) =>
      unwrap(
        suppressLead({
          throwOnError: true,
          body: { email: lead.email ?? "" },
        }),
      ),
    onSuccess: invalidate,
  });

  const leads = data?.items ?? [];
  const toggle = (id: string) => {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const mutationError = research.error ?? drafts.error ?? update.error ?? suppress.error;

  return (
    <main className="mx-auto flex min-h-full max-w-7xl flex-col gap-6 p-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm text-gray-500">Website development pipeline</p>
          <h1 className="text-3xl font-semibold">Lead Generation Studio</h1>
          <p className="mt-1 text-sm text-gray-600">
            {data?.total ?? 0} verified leads stored
          </p>
        </div>
        <button
          type="button"
          className="rounded bg-gray-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          disabled={research.isPending}
          onClick={() => research.mutate()}
        >
          {research.isPending ? "Starting research…" : "Run lead research"}
        </button>
      </header>

      <section className="grid gap-4 rounded-lg border p-4 md:grid-cols-3">
        <label className="flex flex-col gap-1 text-sm">
          Batch size
          <input
            type="number"
            min={1}
            max={100}
            value={batchSize}
            onChange={(event) => setBatchSize(Number(event.target.value))}
            className="rounded border px-3 py-2"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm md:col-span-2">
          Countries, comma separated; blank means all countries
          <input
            value={countries}
            onChange={(event) => setCountries(event.target.value)}
            placeholder="Pakistan, United Arab Emirates"
            className="rounded border px-3 py-2"
          />
        </label>
      </section>

      <section className="grid gap-4 rounded-lg border p-4 md:grid-cols-3">
        <label className="flex flex-col gap-1 text-sm">
          Sender name
          <input
            value={senderName}
            onChange={(event) => setSenderName(event.target.value)}
            className="rounded border px-3 py-2"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Company name
          <input
            value={companyName}
            onChange={(event) => setCompanyName(event.target.value)}
            className="rounded border px-3 py-2"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Contact information
          <input
            value={contactInfo}
            onChange={(event) => setContactInfo(event.target.value)}
            className="rounded border px-3 py-2"
          />
        </label>
        <div className="md:col-span-3">
          <button
            type="button"
            className="rounded bg-blue-700 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            disabled={
              drafts.isPending ||
              selected.size === 0 ||
              !senderName ||
              !companyName ||
              !contactInfo
            }
            onClick={() => drafts.mutate()}
          >
            {drafts.isPending
              ? "Creating drafts…"
              : `Create Gmail drafts for ${selected.size} selected lead${selected.size === 1 ? "" : "s"}`}
          </button>
        </div>
      </section>

      {mutationError ? (
        <p role="alert" className="rounded bg-red-50 p-3 text-sm text-red-700">
          {message(mutationError)}
        </p>
      ) : null}
      {research.isSuccess || drafts.isSuccess ? (
        <p className="rounded bg-green-50 p-3 text-sm text-green-700">
          Workflow started. New results appear after the run completes.
        </p>
      ) : null}

      {isLoading ? <p>Loading leads…</p> : null}
      {error ? <p role="alert">{message(error)}</p> : null}

      <section className="overflow-x-auto rounded-lg border">
        <table className="w-full text-left text-sm">
          <thead className="bg-gray-50 text-xs uppercase text-gray-500">
            <tr>
              <th className="p-3">Select</th>
              <th className="p-3">Business</th>
              <th className="p-3">Location</th>
              <th className="p-3">Score</th>
              <th className="p-3">Website</th>
              <th className="p-3">Email</th>
              <th className="p-3">Outreach</th>
              <th className="p-3">Response</th>
              <th className="p-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {leads.map((lead) => (
              <tr key={lead.id} className="border-t align-top">
                <td className="p-3">
                  <input
                    type="checkbox"
                    aria-label={`Select ${lead.business_name}`}
                    checked={selected.has(lead.id)}
                    disabled={!lead.email}
                    onChange={() => toggle(lead.id)}
                  />
                </td>
                <td className="p-3">
                  <div className="font-medium">{lead.business_name}</div>
                  <div className="text-xs text-gray-500">{lead.category ?? "Not Found"}</div>
                </td>
                <td className="p-3">
                  {[lead.city, lead.country].filter(Boolean).join(", ") || "Not Found"}
                </td>
                <td className="p-3 capitalize">{lead.lead_score}</td>
                <td className="p-3">{lead.website_status.replaceAll("_", " ")}</td>
                <td className="p-3">{lead.email ?? "Not Found"}</td>
                <td className="p-3">{lead.email_status.replaceAll("_", " ")}</td>
                <td className="p-3">{lead.response_status.replaceAll("_", " ")}</td>
                <td className="p-3">
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      className="rounded border px-2 py-1 text-xs"
                      disabled={update.isPending}
                      onClick={() => update.mutate({ id: lead.id, responseStatus: "interested" })}
                    >
                      Interested
                    </button>
                    <button
                      type="button"
                      className="rounded border px-2 py-1 text-xs"
                      disabled={update.isPending}
                      onClick={() => update.mutate({ id: lead.id, responseStatus: "declined" })}
                    >
                      Declined
                    </button>
                    <button
                      type="button"
                      className="rounded border px-2 py-1 text-xs text-red-700"
                      disabled={!lead.email || suppress.isPending}
                      onClick={() => suppress.mutate(lead)}
                    >
                      Opt out
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!isLoading && leads.length === 0 ? (
          <p className="p-6 text-sm text-gray-500">No leads yet. Run lead research to begin.</p>
        ) : null}
      </section>
    </main>
  );
};

export const Route = createFileRoute("/leads")({
  component: Home,
});

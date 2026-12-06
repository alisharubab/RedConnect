"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { RequestDetail } from "@/components/request-detail";

export default function AdminRequestPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <div className="mx-auto max-w-3xl p-4 sm:p-6">
      <Link href="/admin" className="text-link underline">
        Back to board
      </Link>
      <div className="mt-4">
        <RequestDetail id={id} />
      </div>
    </div>
  );
}

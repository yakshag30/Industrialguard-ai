import { useEffect, useState } from "react";

export const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || "http://127.0.0.1:8000";

const readError = async (response) => {
  try {
    const data = await response.json();
    const detail = data?.detail;
    if (typeof detail === "string") return detail;
    if (detail) return JSON.stringify(detail);
  } catch {
    // response body is not JSON
  }
  return `API error (${response.status})`;
};

export const apiGet = async (endpoint) => {
  const response = await fetch(`${BACKEND_URL}${endpoint}`);
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
};

export const apiPost = async (endpoint, body) => {
  const response = await fetch(`${BACKEND_URL}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(await readError(response));
  return response.json();
};

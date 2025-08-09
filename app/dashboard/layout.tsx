"use client";

import React, { useState } from 'react';
import { Sidebar } from '../../components/sidebar'

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <div className="flex h-screen bg-gradient-to-br from-blue-50 via-white to-blue-100">
      <Sidebar />
      <main className="flex-1 overflow-y-auto bg-white/90 backdrop-blur-sm">
        <div className="min-h-full p-6">
          {children}
        </div>
      </main>
    </div>
  )
}
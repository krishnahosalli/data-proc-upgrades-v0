// Clean providers implementation - backup
"use client";

import React from 'react';

interface ProvidersProps {
  children: React.ReactNode;
}

export default function ProvidersClean({ children }: ProvidersProps) {
  return (
    <div suppressHydrationWarning>
      {children}
    </div>
  );
}

'use client';

import { useEffect, useState } from 'react';
import { usePropStore } from '@/store/propStore';
import PropList from '@/components/PropList';
import Filters from '@/components/Filters';
import LoadingIndicator from '@/components/LoadingIndicator';
import Header from '@/components/Header';

export default function Home() {
  const { props, loading, progress, loadProps } = usePropStore();

  useEffect(() => {
    loadProps();
  }, [loadProps]);

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <div className="container mx-auto px-4 py-6">
        <Filters />
        {loading && <LoadingIndicator progress={progress} />}
        <PropList props={props} />
      </div>
    </div>
  );
}


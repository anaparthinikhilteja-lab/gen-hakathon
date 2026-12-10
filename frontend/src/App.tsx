import React, { useState } from 'react';
import { CommandLayout, NavTab } from './components/layout/CommandLayout';
import { SwarmProvider, useSwarm } from './context/SwarmContext';
import { AgentControlPage } from './pages/AgentControlPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { EmergencyCommandPage } from './pages/EmergencyCommandPage';
import { FleetManagementPage } from './pages/FleetManagementPage';
import { LiveMapPage } from './pages/LiveMapPage';
import { ReliefOrdersPage } from './pages/ReliefOrdersPage';
import { SupplyChainPage } from './pages/SupplyChainPage';

const CommandRouter: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');
  const { loading } = useSwarm();

  if (loading) {
    return (
      <div className="min-h-screen bg-[#060a13] flex flex-col items-center justify-center gap-3 text-slate-300">
        <div className="w-10 h-10 rounded-full border-2 border-cyan-500 border-t-transparent animate-spin" />
        <div className="text-sm font-mono tracking-wider text-cyan-400">INITIALIZING AEGIS SWARM COMMAND CENTRE...</div>
      </div>
    );
  }

  return (
    <CommandLayout activeTab={activeTab} onSelectTab={setActiveTab}>
      {activeTab === 'dashboard' && <EmergencyCommandPage onNavigate={setActiveTab} />}
      {activeTab === 'map' && <LiveMapPage />}
      {activeTab === 'supply' && <SupplyChainPage />}
      {activeTab === 'vehicles' && <FleetManagementPage />}
      {activeTab === 'agents' && <AgentControlPage />}
      {activeTab === 'orders' && <ReliefOrdersPage />}
      {activeTab === 'analytics' && <AnalyticsPage />}
    </CommandLayout>
  );
};

export function App() {
  return (
    <SwarmProvider>
      <CommandRouter />
    </SwarmProvider>
  );
}

export default App;

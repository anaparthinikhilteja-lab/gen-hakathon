import React from 'react';
import { ArrowRight, Bot, BrainCircuit, MessageSquareCode, Play, ShieldAlert, Sparkles } from 'lucide-react';
import { useSwarm } from '../context/SwarmContext';
import { StatusBadge } from '../components/common/StatusBadge';

export const AgentControlPage: React.FC = () => {
  const { agents, agentMessages, agentDecisions, busyAction, runSwarmWorkflow, triggerScenario, hasPermission } =
    useSwarm();

  return (
    <div className="space-y-6">
      {/* Control Header */}
      <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <BrainCircuit className="w-5 h-5 text-cyan-400" />
            <h2 className="text-base font-semibold text-white">LangGraph Multi-Agent Orchestration Control Centre</h2>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Monitor specialized autonomous agents, inter-agent message bus, conflict resolutions, and explainable decision traces.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {hasPermission('scenarios:inject') && (
            <button
              disabled={busyAction !== null}
              onClick={() => triggerScenario('flash_flood_bridge_collapse')}
              className="px-3 py-2 rounded-lg bg-orange-500/15 hover:bg-orange-500/25 border border-orange-500/40 text-orange-300 text-xs font-semibold"
            >
              Simulate Flood Escalation
            </button>
          )}
          {hasPermission('agents:run') && (
            <button
              disabled={busyAction !== null}
              onClick={runSwarmWorkflow}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-xs font-semibold"
            >
              <Play className={`w-3.5 h-3.5 ${busyAction === 'swarm' ? 'animate-spin' : ''}`} />
              Execute Full Swarm Cycle
            </button>
          )}
        </div>
      </div>

      {/* 6 Specialized Agents Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {agents.map((a) => (
          <div key={a.agent_id} className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 flex flex-col justify-between gap-3">
            <div>
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-lg bg-[#111a2e] border border-slate-800">
                    <Bot className="w-4 h-4 text-cyan-400" />
                  </div>
                  <h3 className="text-sm font-semibold text-white">{a.name}</h3>
                </div>
                <StatusBadge value={a.status} pulse={a.status === 'monitoring' || a.status === 'coordinating'} />
              </div>
              <p className="mt-2 text-xs text-slate-400 leading-relaxed">{a.role_summary}</p>
            </div>

            <div className="space-y-2 pt-2 border-t border-slate-800/80">
              <div className="text-[11px] bg-[#111a2e] border border-slate-800 rounded-lg p-2.5">
                <span className="text-[10px] font-mono uppercase text-cyan-400 block mb-0.5">Active Task</span>
                <span className="text-slate-200">{a.current_task}</span>
              </div>
              <div className="flex items-center justify-between text-[11px] font-mono text-slate-400">
                <span>Runs: {a.tasks_completed}</span>
                <span className={a.warnings_count > 0 ? 'text-amber-300' : 'text-emerald-400'}>
                  Warnings: {a.warnings_count}
                </span>
                <span>{a.last_run_at ? new Date(a.last_run_at).toLocaleTimeString() : 'Ready'}</span>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Two-Column Bus: Inter-Agent Communication & Explainable Decisions */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {/* Inter-Agent Message Bus */}
        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <MessageSquareCode className="w-4 h-4 text-cyan-400" />
              <h3 className="text-sm font-semibold text-white">Agent-to-Agent Communication Stream</h3>
            </div>
            <span className="text-[11px] font-mono text-slate-400">{agentMessages.length} events</span>
          </div>

          <div className="space-y-2.5 max-h-[460px] overflow-y-auto pr-1">
            {agentMessages.map((m) => (
              <div key={m.id} className="p-3 rounded-lg bg-[#111a2e] border border-slate-800 space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold">
                    <span className="text-cyan-300">{m.sender_agent}</span>
                    <ArrowRight className="w-3 h-3 text-slate-500" />
                    <span className="text-indigo-300">{m.receiver_agent}</span>
                  </div>
                  <StatusBadge value={m.message_type === 'escalation' ? 'awaiting_human' : m.message_type === 'alert' ? 'high' : 'monitoring'} label={m.message_type.replace('_', ' ').toUpperCase()} />
                </div>
                <p className="text-xs text-slate-200 leading-relaxed">{m.summary}</p>
                <div className="flex items-center justify-between text-[10px] font-mono text-slate-500">
                  <span>Run: {m.workflow_run_id}</span>
                  <span>Confidence: {Math.round(m.confidence * 100)}%</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Explainable Decision & Conflict Resolution Log */}
        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-amber-400" />
              <h3 className="text-sm font-semibold text-white">Explainable Decisions &amp; Conflict Resolution</h3>
            </div>
            <span className="text-[11px] font-mono text-slate-400">{agentDecisions.length} logged</span>
          </div>

          <div className="space-y-2.5 max-h-[460px] overflow-y-auto pr-1">
            {agentDecisions.map((d) => (
              <div key={d.id} className="p-3 rounded-lg bg-[#111a2e] border border-slate-800 space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-cyan-300">{d.agent_name}</span>
                  <div className="flex items-center gap-1.5">
                    <StatusBadge value={d.execution_mode} />
                    <StatusBadge value={d.status} />
                  </div>
                </div>
                <div className="text-xs font-bold text-white">{d.decision_title}</div>
                <p className="text-[11px] text-slate-300 leading-relaxed">{d.reasoning}</p>
                <div className="flex items-center justify-between text-[10px] font-mono text-slate-500 pt-1">
                  <span>Confidence: {Math.round(d.confidence_score * 100)}%</span>
                  <span>{new Date(d.created_at).toLocaleString()}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Governance Notice */}
      <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-3.5 flex items-center gap-3 text-xs text-slate-300">
        <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
        <span>
          Autonomous agents analyze, match, and route within simulated telemetry, while all final supplier purchases, hazardous-corridor dispatches, and responder-safety overrides pause at the Human Approval Gate.
        </span>
      </div>
    </div>
  );
};

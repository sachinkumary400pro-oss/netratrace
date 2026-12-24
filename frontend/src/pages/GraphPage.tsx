import { useEffect, useRef, useState } from 'react'
import cytoscape, { type Core } from 'cytoscape'
import { Network, RefreshCw, Search, ShieldAlert } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
} from '@/components/ui'
import { PageLoader } from '@/components/LoadingScreen'

interface GraphResponse {
  nodes: { data: Record<string, any> }[]
  edges: { data: Record<string, any> }[]
  stats: {
    total_nodes: number
    total_edges: number
    shared_indicators: number
    complaint_nodes: number
  }
  disclaimer: string
}

const TYPE_LEGEND = [
  { key: 'complaint', label: 'Complaint', color: '#38BDF8' },
  { key: 'phone', label: 'Phone', color: '#F59E0B' },
  { key: 'upi', label: 'UPI ID', color: '#EF4444' },
  { key: 'url', label: 'URL', color: '#8B5CF6' },
  { key: 'domain', label: 'Domain', color: '#EC4899' },
  { key: 'email', label: 'Email', color: '#10B981' },
  { key: 'social_handle', label: 'Social Handle', color: '#22D3EE' },
]

export function GraphPage() {
  const containerRef = useRef<HTMLDivElement>(null)
  const cyRef = useRef<Core | null>(null)
  const [graphData, setGraphData] = useState<GraphResponse | null>(null)
  const [search, setSearch] = useState('')
  const [sharedOnly, setSharedOnly] = useState(false)
  const [activeTypes, setActiveTypes] = useState<string[]>([])
  const [selectedNode, setSelectedNode] = useState<Record<string, any> | null>(null)
  const [loading, setLoading] = useState(true)

  const loadGraph = () => {
    setLoading(true)
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (sharedOnly) params.set('shared_only', 'true')
    if (activeTypes.length > 0) params.set('types', activeTypes.join(','))
    apiFetch<GraphResponse>(`/api/graph?${params.toString()}`)
      .then(setGraphData)
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    const t = setTimeout(loadGraph, 200)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, sharedOnly, activeTypes.join(',')])

  useEffect(() => {
    if (!containerRef.current || !graphData) return
    if (cyRef.current) {
      cyRef.current.destroy()
      cyRef.current = null
    }
    const cy = cytoscape({
      container: containerRef.current,
      elements: [...graphData.nodes, ...graphData.edges],
      style: [
        {
          selector: 'node',
          style: {
            'background-color': 'data(color)',
            label: 'data(label)',
            color: '#E2E8F0',
            'font-size': 10,
            'font-family': 'JetBrains Mono, monospace',
            'text-valign': 'bottom',
            'text-margin-y': 5,
            width: 'mapData(degree, 1, 8, 26, 52)',
            height: 'mapData(degree, 1, 8, 26, 52)',
            'border-width': 2,
            'border-color': '#0F1D3A',
            'text-wrap': 'ellipsis',
            'text-max-width': '110px',
          },
        },
        {
          selector: 'node[type = "complaint"]',
          style: {
            shape: 'round-rectangle',
            'border-color': '#38BDF8',
            'font-weight': 'bold',
          },
        },
        {
          selector: 'node[?is_shared]',
          style: {
            'border-width': 4,
            'border-color': '#FCA5A5',
            'background-color': '#EF4444',
          },
        },
        {
          selector: 'edge',
          style: {
            width: 1.5,
            'line-color': '#334155',
            'target-arrow-color': '#334155',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            opacity: 0.78,
          },
        },
        {
          selector: 'edge[?is_shared]',
          style: {
            width: 2.6,
            'line-color': '#EF4444',
            'target-arrow-color': '#EF4444',
            opacity: 0.95,
          },
        },
        {
          selector: 'node:selected',
          style: {
            'border-width': 4,
            'border-color': '#FFFFFF',
          },
        },
      ],
      layout: {
        name: 'cose',
        animate: false,
        nodeRepulsion: () => 450000,
        idealEdgeLength: () => 95,
        padding: 36,
      },
    })

    cy.on('tap', 'node', (evt) => {
      setSelectedNode(evt.target.data())
    })
    cy.on('tap', (evt) => {
      if (evt.target === cy) setSelectedNode(null)
    })

    cyRef.current = cy
    return () => {
      cy.destroy()
      cyRef.current = null
    }
  }, [graphData])

  const toggleType = (key: string) => {
    setActiveTypes((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    )
  }

  return (
    <div className="space-y-4">
      {/* Ethical safeguard banner */}
      <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-lg bg-red-500/10 border border-red-500/30 text-red-200 text-xs">
        <ShieldAlert className="h-4 w-4 text-red-400 shrink-0" />
        <span>
          <strong>Ethical Safeguard:</strong>{' '}
          {graphData?.disclaimer ||
            'Shared indicators highlight investigative correlations only — never automatic proof of individual guilt or criminal identity.'}
        </span>
      </div>

      {/* Filter Bar */}
      <Card>
        <CardContent className="p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5 flex-1">
            <div className="relative min-w-[210px] flex-1 max-w-xs">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search phone, UPI, case #, URL..."
                className="pl-9 text-xs"
              />
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer px-2.5 py-1.5 rounded-lg bg-navy-950/70 border border-navy-700">
              <input
                type="checkbox"
                checked={sharedOnly}
                onChange={(e) => setSharedOnly(e.target.checked)}
                className="rounded"
              />
              Highlight Shared Indicators Only
            </label>
          </div>
          <div className="flex items-center gap-2 text-xs">
            {graphData && (
              <>
                <Badge variant="blue">{graphData.stats.total_nodes} nodes</Badge>
                <Badge>{graphData.stats.total_edges} edges</Badge>
                <Badge variant="red">{graphData.stats.shared_indicators} shared</Badge>
              </>
            )}
            <Button size="sm" variant="outline" onClick={() => cyRef.current?.fit()}>Fit View</Button>
            <Button size="sm" variant="secondary" onClick={loadGraph}>
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Type legend pills */}
      <div className="flex flex-wrap gap-2">
        {TYPE_LEGEND.map((t) => {
          const active = activeTypes.includes(t.key)
          return (
            <button
              key={t.key}
              onClick={() => toggleType(t.key)}
              className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs border transition-colors ${
                active
                  ? 'bg-navy-700 border-cyber-blue text-white'
                  : 'bg-navy-900/80 border-navy-700 text-slate-300 hover:border-navy-500'
              }`}
            >
              <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: t.color }} />
              {t.label}
            </button>
          )
        })}
        <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-red-500/15 border border-red-500/40 text-red-300">
          <span className="h-2.5 w-2.5 rounded-full bg-red-500 ring-2 ring-red-300/60" />
          Shared Across 2+ Cases
        </span>
      </div>

      {/* Graph Canvas + Inspector */}
      <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
        <Card className="xl:col-span-3 overflow-hidden">
          <CardHeader className="py-3">
            <CardTitle className="flex items-center gap-2">
              <Network className="h-4 w-4 text-cyber-blue" />
              Interactive Cytoscape.js Intelligence Network
            </CardTitle>
          </CardHeader>
          <div className="relative h-[580px] bg-navy-950/95">
            {loading && (
              <div className="absolute inset-0 z-10 flex items-center justify-center bg-navy-950/80">
                <PageLoader label="Computing relationship topology..." />
              </div>
            )}
            <div ref={containerRef} className="w-full h-full" />
          </div>
        </Card>

        <Card className="xl:col-span-1">
          <CardHeader className="py-3">
            <CardTitle>Node Inspector</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            {selectedNode ? (
              <>
                <div className="flex items-center gap-2 flex-wrap">
                  <Badge variant={selectedNode.is_shared ? 'red' : 'blue'}>
                    {String(selectedNode.type || '').toUpperCase()}
                  </Badge>
                  {selectedNode.is_shared && <Badge variant="red">SHARED INDICATOR</Badge>}
                </div>
                <div>
                  <div className="text-slate-400 text-[10px] uppercase">Label / Identifier</div>
                  <div className="font-mono text-white break-all mt-0.5 text-sm">{selectedNode.label}</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px] uppercase">Graph Connections (Degree)</div>
                  <div className="font-mono text-cyber-blue text-base font-bold">{selectedNode.degree}</div>
                </div>
                {selectedNode.meta?.title && (
                  <div>
                    <div className="text-slate-400 text-[10px] uppercase">Case Title</div>
                    <div className="text-slate-200 mt-0.5">{selectedNode.meta.title}</div>
                  </div>
                )}
                {selectedNode.meta?.district && (
                  <div>
                    <div className="text-slate-400 text-[10px] uppercase">District / Risk</div>
                    <div className="text-slate-200 mt-0.5">
                      {selectedNode.meta.district} · {selectedNode.meta.risk_level} ({selectedNode.meta.risk_score})
                    </div>
                  </div>
                )}
                {Array.isArray(selectedNode.complaint_refs) && selectedNode.complaint_refs.length > 0 && (
                  <div>
                    <div className="text-slate-400 text-[10px] uppercase mb-1.5">
                      Linked Complaints ({selectedNode.complaint_refs.length})
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {selectedNode.complaint_refs.map((ref: string) => (
                        <Badge key={ref} variant="outline" className="font-mono">{ref}</Badge>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <p className="text-slate-400 leading-relaxed py-8 text-center">
                Click any node in the intelligence graph to inspect metadata, connection degree,
                and linked complaint references. Drag to rearrange, scroll to zoom.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

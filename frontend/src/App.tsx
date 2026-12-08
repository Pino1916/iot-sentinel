import { useCallback, useEffect, useMemo, useState } from 'react'
import { Activity, AlertTriangle, Check, ChevronDown, ChevronRight, CircleHelp, Clipboard, Cpu, Gauge, Globe2, Menu, Moon, MoreHorizontal, Network, RefreshCw, Router, Search, ShieldCheck, Smartphone, Sun, Wifi, X } from 'lucide-react'
import './App.css'

type Device = { id: number; name: string; ip: string | null; mac: string | null; vendor: string | null; category: string; confidence: string; risk: string; source_kind?: string; last_seen?: string | null }
type Dashboard = { host: { hostname: string; ip: string | null; mac: string | null; interface: string | null }; network: { cidr: string | null; status: string }; devices: Device[] }
type View = 'network' | 'devices' | 'about'
type Theme = 'dark' | 'light'

const fallback: Dashboard = { host: { hostname: 'This device', ip: null, mac: null, interface: null }, network: { cidr: null, status: 'local only' }, devices: [] }

function readTheme(): Theme {
  try { return localStorage.getItem('iot-sentinel-theme') === 'light' ? 'light' : 'dark' } catch { return 'dark' }
}

function App() {
  const [data, setData] = useState<Dashboard>(fallback)
  const [loading, setLoading] = useState(true)
  const [view, setView] = useState<View>('network')
  const [selected, setSelected] = useState<Device | null>(null)
  const [query, setQuery] = useState('')
  const [menu, setMenu] = useState(false)
  const [theme, setTheme] = useState<Theme>(readTheme)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)

  const showNotice = useCallback((message: string) => {
    setNotice(message)
    window.setTimeout(() => setNotice(current => current === message ? '' : current), 2600)
  }, [])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const response = await fetch('/api/dashboard', { headers: { Accept: 'application/json' } })
      if (!response.ok) throw new Error(`Dashboard API returned ${response.status}.`)
      const result = await response.json() as Dashboard
      if (!result.host || !Array.isArray(result.devices) || !result.network) throw new Error('The dashboard API returned an invalid response.')
      setData(result)
      setError('')
      setUpdatedAt(new Date())
      showNotice('Device inventory refreshed.')
    } catch (e) {
      const message = e instanceof Error ? e.message : 'Could not connect to the local API.'
      setError(message.includes('Failed to fetch') ? 'Could not reach the local API. Start it with the command shown below.' : message)
    } finally { setLoading(false) }
  }, [showNotice])

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/dashboard', { headers: { Accept: 'application/json' }, signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error(`Dashboard API returned ${response.status}.`)
        return response.json() as Promise<Dashboard>
      })
      .then(result => {
        if (!result.host || !Array.isArray(result.devices) || !result.network) throw new Error('The dashboard API returned an invalid response.')
        setData(result)
        setError('')
        setUpdatedAt(new Date())
      })
      .catch(e => {
        if (controller.signal.aborted) return
        const message = e instanceof Error ? e.message : 'Could not connect to the local API.'
        setError(message.includes('Failed to fetch') ? 'Could not reach the local API. Start it with the command shown below.' : message)
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [])
  useEffect(() => {
    try { localStorage.setItem('iot-sentinel-theme', theme) } catch { /* Theme still applies for this session. */ }
  }, [theme])

  const filteredDevices = useMemo(() => data.devices.filter(device => `${device.name} ${device.ip ?? ''} ${device.mac ?? ''} ${device.vendor ?? ''} ${device.category}`.toLowerCase().includes(query.trim().toLowerCase())), [data.devices, query])
  const risky = data.devices.filter(device => ['high', 'critical'].includes(device.risk.toLowerCase())).length
  const total = data.devices.length + 1

  async function copyAddress() {
    const address = `IP: ${data.host.ip ?? 'Unavailable'}\nMAC: ${data.host.mac ?? 'Unavailable'}`
    if (!data.host.ip && !data.host.mac) { showNotice('No IP or MAC address is available to copy yet.'); return }
    try {
      await navigator.clipboard.writeText(address)
      showNotice('IP and MAC address copied to clipboard.')
    } catch { showNotice('Clipboard access was blocked. Open this app on localhost and try again.') }
  }

  function navigate(next: View) { setView(next); setMenu(false); setQuery(''); window.scrollTo({ top: 0, behavior: 'smooth' }) }

  function hostDevice(): Device {
    return { id: -1, name: data.host.hostname, ip: data.host.ip, mac: data.host.mac, vendor: data.host.interface, category: 'This device · running IoT Sentinel', confidence: 'LOCAL', risk: 'Protected' }
  }

  function deviceRows() {
    if (loading && data.devices.length === 0) return <div className="empty-inventory"><RefreshCw size={20} className="spin"/><span>Loading your local inventory…</span></div>
    if (filteredDevices.length === 0 && query.trim()) return <div className="empty-inventory"><Search size={21}/><strong>No matching devices</strong><span>Try another device name, IP, MAC, or vendor.</span><button onClick={() => setQuery('')}>Clear search <X size={14}/></button></div>
    if (filteredDevices.length === 0) return <div className="empty-inventory"><div className="empty-icon"><Network size={22}/></div><strong>No discovered devices yet</strong><span>Devices saved by IoT Sentinel will appear here.</span><button onClick={() => void load()}>Refresh inventory <RefreshCw size={14}/></button></div>
    return filteredDevices.map((device, index) => <button className="device-row" key={device.id} onClick={() => setSelected(device)}><span className={`device-avatar avatar-${index % 4}`}>{device.category.toLowerCase().includes('phone') ? <Smartphone size={19}/> : device.category.toLowerCase().includes('router') ? <Router size={19}/> : <Cpu size={19}/>}</span><span className="device-main"><span className="device-name">{device.name}{device.source_kind === 'synthetic' && <span className="demo-tag">DEMO DATA</span>}</span><span className="device-meta">{device.ip ?? 'IP unavailable'} <i/> {device.vendor ?? device.category}</span></span><span className={`risk-pill risk-${device.risk.toLowerCase()}`}>{device.risk}</span><ChevronRight className="row-chevron" size={18}/></button>)
  }

  return <div className="app-shell" data-theme={theme}>
    <header className="topbar">
      <button className="icon-button" aria-label="Open navigation" aria-expanded={menu} onClick={() => setMenu(open => !open)}><Menu size={21}/></button>
      <button className="brand" onClick={() => navigate('network')}><span className="brand-mark"><ShieldCheck size={18}/></span><span>IoT <b>SENTINEL</b></span></button>
      <button className="top-network" onClick={() => navigate('devices')} title="Open device inventory"><span className="online-dot"/> {total} devices <ChevronDown size={14}/></button>
      <button className="icon-button refresh" aria-label="Refresh device inventory" disabled={loading} onClick={() => void load()}><RefreshCw size={17} className={loading ? 'spin' : ''}/></button>
      <button className="icon-button theme-toggle" aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`} title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`} onClick={() => setTheme(current => current === 'dark' ? 'light' : 'dark')}>{theme === 'dark' ? <Sun size={18}/> : <Moon size={18}/>}</button>
    </header>

    {menu && <><button className="menu-dismiss" aria-label="Close navigation menu" onClick={() => setMenu(false)}/><nav className="menu-pop" aria-label="Dashboard sections"><button className={view === 'network' ? 'selected' : ''} onClick={() => navigate('network')}><Network size={16}/>Network dashboard</button><button className={view === 'devices' ? 'selected' : ''} onClick={() => navigate('devices')}><Smartphone size={16}/>Device inventory<span className="menu-count">{total}</span></button><button className={view === 'about' ? 'selected' : ''} onClick={() => navigate('about')}><CircleHelp size={16}/>About IoT Sentinel</button></nav></>}

    <main className="content">
      <div className="welcome-row"><div><div className="eyebrow">{view === 'network' ? 'HOME NETWORK' : view === 'devices' ? 'LOCAL INVENTORY' : 'PROJECT INFORMATION'} {view !== 'about' && <span className="live-pill"><span className="online-dot"/> LOCAL</span>}</div><h1>{view === 'network' ? 'Network dashboard' : view === 'devices' ? 'Device inventory' : 'About IoT Sentinel'}</h1><p className="subtitle">{view === 'network' ? 'A clear view of this computer and your saved network inventory.' : view === 'devices' ? 'Search and inspect devices recorded in your local inventory.' : 'Understand what this dashboard reads and how to use it.'}</p></div><div className="connection-badge"><Wifi size={16}/><span>{data.network.status === 'connected' ? 'Connected' : 'Local only'}</span></div></div>

      {error && <div className="notice error-notice" role="alert"><AlertTriangle size={17}/><span>{error}<br/><code>python -m uvicorn app.web:app --reload</code></span><button aria-label="Dismiss error" onClick={() => setError('')}><X size={16}/></button></div>}

      {view === 'network' && <>
        <section className="hero-card">
          <div className="hero-copy"><span className="eyebrow">YOUR NETWORK</span><h2>{data.network.cidr ?? 'Network not detected'}</h2><p><span className={data.network.status === 'connected' ? 'online-dot' : 'offline-dot'}/> {data.network.status === 'connected' ? 'Connected · host details available' : 'Host details unavailable'}</p></div>
          <div className="router-art"><div className="wifi-ring ring-one"/><div className="wifi-ring ring-two"/><Router size={54} strokeWidth={1.2}/><span className="router-led"/></div>
          <div className="hero-divider"/>
          <div className="hero-stats"><div><span className="stat-icon cyan"><Network size={17}/></span><span className="stat-label">Inventory</span><strong>{total}</strong><small>including this computer</small></div><div><span className="stat-icon green"><ShieldCheck size={17}/></span><span className="stat-label">Inventory risk</span><strong className="status-text">{risky ? 'Review needed' : 'No high risks'}</strong><small>{risky ? `${risky} high or critical risk` : 'No high or critical risk recorded'}</small></div></div>
        </section>

        <div className="section-heading"><div><span className="eyebrow">SAVED DEVICES</span><h2>Device list <span className="count">{total}</span></h2></div><button className="text-button" onClick={() => navigate('devices')}>View all devices <ChevronRight size={16}/></button></div>
        <div className="device-layout">
          <section className="device-panel"><div className="panel-toolbar"><div className="online-caption"><span className="online-dot"/> This computer <span className="muted">· {data.devices.length} saved</span></div><button className="toolbar-action" disabled={loading} onClick={() => void load()}><RefreshCw size={14} className={loading ? 'spin' : ''}/><span>Refresh</span></button></div>
            <button className="host-row" onClick={() => setSelected(hostDevice())}><span className="device-avatar host-avatar"><Cpu size={21}/></span><span className="device-main"><span className="device-name">{data.host.hostname} <span className="this-device">THIS DEVICE</span></span><span className="device-meta"><span className="ip-value">IP {data.host.ip ?? 'Not detected'}</span><i/><span className="mac-value">MAC {data.host.mac ?? 'Not detected'}</span></span></span><span className="host-indicator"><span className={data.host.ip ? 'online-dot' : 'offline-dot'}/>{data.host.ip ? 'Online' : 'Local'}</span><ChevronRight className="row-chevron" size={18}/></button>
            {data.devices.slice(0, 4).map((device, index) => <button className="device-row" key={device.id} onClick={() => setSelected(device)}><span className={`device-avatar avatar-${index % 4}`}><Cpu size={19}/></span><span className="device-main"><span className="device-name">{device.name}{device.source_kind === 'synthetic' && <span className="demo-tag">DEMO DATA</span>}</span><span className="device-meta">{device.ip ?? 'IP unavailable'} <i/> {device.vendor ?? device.category}</span></span><span className={`risk-pill risk-${device.risk.toLowerCase()}`}>{device.risk}</span><ChevronRight className="row-chevron" size={18}/></button>)}
            {data.devices.length === 0 && <div className="empty-search">No saved network devices yet. Existing CLI scans and demo records appear here.</div>}
            <div className="panel-footer"><span><Activity size={14}/> {updatedAt ? `Updated ${updatedAt.toLocaleTimeString()}` : 'Waiting for first refresh'}</span><button onClick={() => navigate('devices')}>Open inventory <ChevronRight size={13}/></button></div>
          </section>
          <aside className="side-column"><section className="side-card health-card"><div className="side-title"><span className="side-icon green"><Gauge size={17}/></span><span>Inventory overview</span><CircleHelp size={15}/></div><div className="health-score"><div className="score-ring"><ShieldCheck size={25}/></div><div><strong>{risky ? 'Review recorded risks' : 'No high risks recorded'}</strong><span>{data.devices.length ? `${risky} high / critical risk devices` : 'No inventory findings'}</span></div></div><div className="health-bar"><i style={{ width: `${Math.max(8, 100 - risky * 18)}%` }}/></div><p>This reflects stored IoT Sentinel risk labels. It is not a live router security check.</p></section>
            <section className="side-card quick-card"><div className="side-title"><span className="side-icon blue"><Globe2 size={17}/></span><span>Quick actions</span><MoreHorizontal size={17}/></div><button onClick={() => void load()} disabled={loading}><span className="quick-icon"><RefreshCw size={16} className={loading ? 'spin' : ''}/></span><span><b>Refresh devices</b><small>Reload the local inventory</small></span><ChevronRight size={16}/></button><button onClick={() => void copyAddress()}><span className="quick-icon"><Clipboard size={16}/></span><span><b>Copy this device address</b><small>Copy IP and MAC details</small></span><ChevronRight size={16}/></button><button onClick={() => navigate('about')}><span className="quick-icon"><CircleHelp size={16}/></span><span><b>About this dashboard</b><small>Data sources and controls</small></span><ChevronRight size={16}/></button></section></aside>
        </div>
        <div className="privacy-note"><ShieldCheck size={14}/> This view uses local interface details and the saved IoT Sentinel inventory.</div>
      </>}

      {view === 'devices' && <>
        <section className="inventory-summary"><div><span className="summary-icon cyan"><Cpu size={19}/></span><span><strong>{total}</strong><small>devices shown, including this computer</small></span></div><div><span className="summary-icon green"><ShieldCheck size={19}/></span><span><strong>{risky}</strong><small>high or critical saved risks</small></span></div><button className="primary-action" onClick={() => void load()} disabled={loading}><RefreshCw size={15} className={loading ? 'spin' : ''}/>Refresh inventory</button></section>
        <section className="device-panel inventory-panel"><div className="panel-toolbar"><div className="online-caption">SAVED INVENTORY <span className="muted">· {data.devices.length} records</span></div><label className="search-box"><Search size={15}/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search name, IP, MAC, vendor" aria-label="Search inventory"/>{query && <button onClick={() => setQuery('')} aria-label="Clear search"><X size={14}/></button>}</label></div><button className="host-row" onClick={() => setSelected(hostDevice())}><span className="device-avatar host-avatar"><Cpu size={21}/></span><span className="device-main"><span className="device-name">{data.host.hostname} <span className="this-device">THIS DEVICE</span></span><span className="device-meta"><span className="ip-value">IP {data.host.ip ?? 'Not detected'}</span><i/><span className="mac-value">MAC {data.host.mac ?? 'Not detected'}</span></span></span><span className="host-indicator"><span className={data.host.ip ? 'online-dot' : 'offline-dot'}/>{data.host.ip ? 'Online' : 'Local'}</span><ChevronRight className="row-chevron" size={18}/></button>{deviceRows()}<div className="panel-footer"><span><Activity size={14}/> {updatedAt ? `Last refreshed ${updatedAt.toLocaleString()}` : 'Refresh to load latest records'}</span><span>{filteredDevices.length} of {data.devices.length} saved</span></div></section>
        <div className="privacy-note"><ShieldCheck size={14}/> Inventory records come from the local IoT Sentinel database. This page does not scan your network.</div>
      </>}

      {view === 'about' && <section className="about-grid"><article className="about-card about-intro"><span className="about-mark"><ShieldCheck size={26}/></span><span className="eyebrow">LOCAL NETWORK INVENTORY</span><h2>IoT Sentinel</h2><p>A local dashboard for viewing the computer running this app and devices already recorded by IoT Sentinel.</p><div className="about-status"><span className={data.network.status === 'connected' ? 'online-dot' : 'offline-dot'}/>{data.network.status === 'connected' ? `Network detected · ${data.network.cidr}` : 'No private network detected'}</div></article>
        <article className="about-card"><div className="side-title"><span className="side-icon blue"><Sun size={17}/></span><span>Appearance</span></div><p>Choose a theme for this browser. Your preference is saved on this device.</p><div className="theme-options"><button className={theme === 'dark' ? 'theme-option active' : 'theme-option'} onClick={() => setTheme('dark')}><Moon size={18}/><span><b>Dark</b><small>Low-light interface</small></span>{theme === 'dark' && <Check size={16}/>}</button><button className={theme === 'light' ? 'theme-option active' : 'theme-option'} onClick={() => setTheme('light')}><Sun size={18}/><span><b>Light</b><small>Bright, high-contrast interface</small></span>{theme === 'light' && <Check size={16}/>}</button></div></article>
        <article className="about-card"><div className="side-title"><span className="side-icon green"><Network size={17}/></span><span>What this app reads</span></div><ul className="about-list"><li><b>This computer</b><span>Hostname, active private IPv4, interface, and MAC when available.</span></li><li><b>Saved inventory</b><span>Devices and risk labels already stored in the local database.</span></li><li><b>Refresh</b><span>Fetches the latest available host details and inventory from the local API.</span></li></ul></article>
        <article className="about-card"><div className="side-title"><span className="side-icon green"><ShieldCheck size={17}/></span><span>Local by design</span></div><p>The dashboard does not automatically scan networks. Device discovery remains an explicit CLI operation that checks for authorization before scanning.</p><div className="about-actions"><button className="secondary-action" onClick={() => void copyAddress()}><Clipboard size={15}/>Copy this computer’s IP and MAC</button><button className="secondary-action" onClick={() => void load()} disabled={loading}><RefreshCw size={15} className={loading ? 'spin' : ''}/>Refresh local data</button></div></article>
      </section>}
    </main>

    <nav className="bottom-nav" aria-label="Main navigation"><button className={view === 'network' ? 'active' : ''} onClick={() => navigate('network')}><Network size={19}/><span>Network</span></button><button className={view === 'devices' ? 'active' : ''} onClick={() => navigate('devices')}><Smartphone size={19}/><span>Devices</span></button><button className={view === 'about' ? 'active' : ''} onClick={() => navigate('about')}><MoreHorizontal size={19}/><span>More</span></button></nav>

    {notice && <div className="toast" role="status"><Check size={16}/>{notice}</div>}
    {selected && <div className="modal-backdrop" onClick={() => setSelected(null)}><section className="detail-modal" role="dialog" aria-modal="true" aria-labelledby="device-detail-title" onClick={event => event.stopPropagation()}><div className="modal-top"><span className="side-icon blue"><Cpu size={18}/></span><button className="icon-button" onClick={() => setSelected(null)} aria-label="Close details"><X size={19}/></button></div><span className="eyebrow">DEVICE DETAILS</span><h2 id="device-detail-title">{selected.name}</h2><p className="modal-sub">{selected.category}</p><div className="detail-lines"><div><span>IP address</span><strong className={selected.id === -1 ? 'ip-value' : ''}>{selected.ip ?? 'Unavailable'}</strong></div><div><span>MAC address</span><strong className={selected.id === -1 ? 'mac-value' : ''}>{selected.mac ?? 'Unavailable'}</strong></div><div><span>Vendor / interface</span><strong>{selected.vendor ?? 'Unknown'}</strong></div><div><span>Identification confidence</span><strong>{selected.confidence}</strong></div><div><span>Risk status</span><strong>{selected.risk}</strong></div>{selected.last_seen && <div><span>Last seen</span><strong>{new Date(selected.last_seen).toLocaleString()}</strong></div>}</div><button className="modal-action" onClick={() => selected.id === -1 ? void copyAddress() : setSelected(null)}>{selected.id === -1 ? 'Copy IP and MAC' : 'Close details'} {selected.id === -1 ? <Clipboard size={15}/> : <X size={15}/>}</button></section></div>}
  </div>
}

export default App

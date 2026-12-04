import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { LayoutDashboard, ClipboardList, Laptop, Bell, UserPlus, ListChecks, History, Activity, Siren, BriefcaseBusiness, MessageSquare, Ticket, BarChart3, FileText, LogOut, Bot, Shield } from 'lucide-react'
import useAuthStore from '../store/authStore'
import clsx from 'clsx'

const everyone = ['user', 'agent', 'admin', 'manager']
const nav = [
  { to: '/overview', icon: LayoutDashboard, label: 'Overview', roles: everyone },
  { to: '/requests', icon: ClipboardList, label: 'Service Requests', roles: everyone },
  { to: '/approvals', icon: ListChecks, label: 'Approvals', roles: ['manager', 'admin'] },
  { to: '/assets', icon: Laptop, label: 'Assets', roles: everyone },
  { to: '/onboarding', icon: UserPlus, label: 'Onboarding', roles: ['agent', 'manager', 'admin'] },
  { to: '/notifications', icon: Bell, label: 'Notifications', roles: everyone },
  { to: '/people', icon: UserPlus, label: 'People & Roles', roles: ['admin'] },
  { to: '/audit', icon: History, label: 'Request Audit', roles: ['admin'] },
  { to: '/chat', icon: MessageSquare, label: 'AI Assistant', roles: ['user', 'agent', 'admin', 'manager'] },
  { to: '/my-tickets', icon: Ticket, label: 'My Tickets', roles: ['user', 'agent', 'admin', 'manager'] },
  { to: '/service-health', icon: Activity, label: 'Service Health', roles: ['user', 'agent', 'admin', 'manager'] },
  { to: '/incidents', icon: Siren, label: 'Incidents', roles: ['user', 'agent', 'admin', 'manager'] },
  { to: '/business-operations', icon: BriefcaseBusiness, label: 'Business Operations', roles: ['agent', 'admin'] },
  { to: '/tickets', icon: Ticket, label: 'Manage Tickets', roles: ['agent', 'admin'] },
  { to: '/analytics', icon: BarChart3, label: 'Analytics', roles: ['admin'] },
  { to: '/documents', icon: FileText, label: 'Knowledge Base', roles: ['agent', 'admin'] },
]

export function SidebarNavigation({ role }) {
  return (
    <nav className="flex-1 min-h-0 overflow-y-auto px-1 sm:px-3 py-4 space-y-1">
      {nav.filter((item) => item.roles.includes(role)).map(({ to, icon: Icon, label }) => (
        <NavLink
          key={to}
          to={to}
          aria-label={label}
          title={label}
          className={({ isActive }) => clsx(
            'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all',
            isActive
              ? 'bg-brand-600/20 text-brand-400 border border-brand-600/30'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          )}
        >
          <Icon size={16} />
          <span className="hidden sm:inline">{label}</span>
        </NavLink>
      ))}
    </nav>
  )
}

export default function Layout() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-14 sm:w-60 flex-shrink-0 flex flex-col bg-slate-900 border-r border-slate-800">
        {/* Logo */}
        <div className="flex items-center gap-3 px-3 sm:px-5 py-5 border-b border-slate-800">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <Bot size={16} className="text-white" />
          </div>
          <div className="hidden sm:block">
            <p className="text-sm font-semibold text-slate-100">Nexora Technologies</p>
            <p className="text-xs text-slate-400">Service Desk</p>
          </div>
        </div>

        {/* Nav */}
        <SidebarNavigation role={user?.role} />

        {/* User */}
        <div className="px-3 py-4 border-t border-slate-800">
          <div className="flex items-center gap-3 px-3 py-2 mb-1">
            <div className="w-7 h-7 rounded-full bg-brand-600 flex items-center justify-center text-xs font-bold text-white">
              {user?.name?.[0]?.toUpperCase()}
            </div>
            <div className="hidden sm:block flex-1 min-w-0">
              <p className="text-xs font-medium text-slate-200 truncate">{user?.name}</p>
              <p className="text-xs text-slate-500 truncate capitalize flex items-center gap-1">
                {user?.role === 'admin' && <Shield size={10} className="text-amber-400" />}
                {user?.role}
              </p>
            </div>
          </div>
          <button onClick={handleLogout} aria-label="Sign out" className="w-full flex items-center gap-3 sm:px-3 py-2 text-sm text-slate-400 hover:text-red-400 hover:bg-red-500/5 rounded-lg transition-all">
            <LogOut size={14} />
            <span className="hidden sm:inline">Sign out</span>
          </button>
        </div>
      </aside>

      {/* Main */}
      <main className="min-w-0 flex-1 overflow-hidden">
        <Outlet />
      </main>
    </div>
  )
}

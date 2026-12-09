import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { StaticRouter } from 'react-router-dom/server.js'
import { createServer } from 'vite'

let vite
let SidebarNavigation
let OperationsPage
let BusinessOperationsPage

before(async () => {
  vite = await createServer({ server: { middlewareMode: true, hmr: false, watch: null } })
  const [layout, health, business] = await Promise.all([
    vite.ssrLoadModule('/src/components/Layout.jsx'),
    vite.ssrLoadModule('/src/pages/OperationsPage.jsx'),
    vite.ssrLoadModule('/src/pages/BusinessOperationsPage.jsx'),
  ])
  SidebarNavigation = layout.SidebarNavigation
  OperationsPage = health.default
  BusinessOperationsPage = business.default
})

after(async () => { await vite?.close() })

function render(Component, props = {}) {
  return renderToStaticMarkup(createElement(StaticRouter, { location: '/' }, createElement(Component, props)))
}

test('employee navigation includes health and incidents with staff views hidden', () => {
  const html = render(SidebarNavigation, { role: 'user' })
  assert.match(html, /Service Health/)
  assert.match(html, /Incidents/)
  assert.doesNotMatch(html, /Business Operations|Manage Tickets|Analytics/)
})

test('engineer has tickets but no backup or payment controls', () => {
  const html = render(SidebarNavigation, { role: 'agent' })
  assert.doesNotMatch(html, /Business Operations|Backup/)
  assert.match(render(SidebarNavigation, { role: 'admin' }), /Backup &amp; Recovery/)
  assert.match(html, /Manage Tickets/)
  assert.doesNotMatch(html, /Analytics/)
})

test('operations pages display a loading state before persisted data arrives', () => {
  assert.match(render(OperationsPage), /Loading operational data/)
  assert.match(render(OperationsPage, { showIncidents: true }), /<h1[^>]*>Incidents<\/h1>/)
  assert.match(render(BusinessOperationsPage), /Loading recoveries/)
})

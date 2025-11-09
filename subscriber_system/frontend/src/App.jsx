import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import ErrorBoundary from './components/ErrorBoundary';
import PageTransition from './components/PageTransition';
import MainLayout from './layouts/MainLayout';
import Home from './pages/Home';
import Articles from './pages/Articles';
import ArticlePage from './pages/ArticlePage';
import AdminStudio from './pages/AdminStudio';
import Login from './pages/Login';
import SearchResults from './pages/SearchResults';
import { SkipLink } from './utils/accessibility';
import { useOffline } from './utils/offline';
import { OfflineIndicator } from './components/LoadingStates';
import { useKeyboard } from './utils/keyboard';

function App() {
  const { isOffline } = useOffline();
  
  // Global keyboard shortcuts
  useKeyboard({
    '/': () => {
      const searchInput = document.querySelector('input[type="search"], input[placeholder*="search" i]');
      searchInput?.focus();
    },
    'h': () => window.location.href = '/',
    'a': () => window.location.href = '/articles',
    '?': () => {
      // Show keyboard shortcuts help
      console.log('Keyboard shortcuts: / (search), h (home), a (articles), ? (help)');
    }
  });
  
  return (
    <ErrorBoundary>
      <SkipLink />
      <OfflineIndicator isOffline={isOffline} />
      <Router>
        <PageTransition>
          <div id="main-content">
            <Routes>
              {/* Admin Routes */}
              <Route path="/login" element={<Login />} />
              <Route path="/admin" element={<AdminStudio />} />
              
              {/* Article Page - No Layout */}
              <Route path="/article/:id" element={<ArticlePage />} />
              
              {/* Search Results */}
              <Route path="/search" element={
                <MainLayout>
                  <SearchResults />
                </MainLayout>
              } />
              
              {/* Public Routes with Layout */}
              <Route path="/" element={
                <MainLayout>
                  <Home />
                </MainLayout>
              } />
              <Route path="/articles" element={
                <MainLayout>
                  <Articles />
                </MainLayout>
              } />
            </Routes>
          </div>
        </PageTransition>
      </Router>
    </ErrorBoundary>
  );
}

export default App;

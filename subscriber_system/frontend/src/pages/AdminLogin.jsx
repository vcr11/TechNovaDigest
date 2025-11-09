import React, { useState, useEffect } from 'react';

export default function AdminLogin({ setCurrentPage }) {
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    // Check if already logged in
    if (sessionStorage.getItem('adminSecret')) {
      setCurrentPage('admin');
    }
  }, [setCurrentPage]);

  const handleLogin = (e) => {
    e.preventDefault();
    setError('');

    if (password === import.meta.env.VITE_ADMIN_SECRET) {
      sessionStorage.setItem('adminSecret', password);
      setCurrentPage('admin');
    } else {
      setError('Incorrect password');
      setPassword('');
    }
  };

  return (
    <div className="min-h-screen bg-[#1e1e1e] text-white flex flex-col items-center justify-center">
      <div className="bg-gray-800 p-8 rounded-lg shadow-lg w-full max-w-md">
        <h1 className="text-3xl font-bold text-[#5afad6] mb-6 text-center">Admin Login</h1>
        
        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <input
              type="password"
              placeholder="Enter Admin Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full p-3 bg-gray-700 text-white rounded-lg outline-none focus:ring-2 focus:ring-[#5afad6]"
              required
            />
          </div>
          
          {error && (
            <p className="text-red-400 text-sm">{error}</p>
          )}
          
          <button
            type="submit"
            className="w-full bg-[#5afad6] text-black font-semibold py-3 rounded-lg hover:bg-[#4be8c0] transition-colors"
          >
            Login
          </button>
        </form>
        
        <div className="mt-6 text-center">
          <button
            onClick={() => setCurrentPage('home')}
            className="text-gray-400 hover:text-white transition-colors"
          >
            ← Back to Home
          </button>
        </div>
      </div>
    </div>
  );
}
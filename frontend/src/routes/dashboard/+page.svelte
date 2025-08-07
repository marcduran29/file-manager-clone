<script lang="ts">
	import FileManager from '$lib/components/FileManager.svelte';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { apiClient } from '$lib/api';
	import Notification from '$lib/components/Notification.svelte';
	import LoadingSpinner from '$lib/components/LoadingSpinner.svelte';
	import { dev } from '$app/environment';

	let currentUser: any = null;
	let loading = true;
	let notificationMessage: string | null = null;
	
	// Admin Panel state
	let showAdminPanel = false;
	let mongoStatus = 'checking';


	onMount(async () => {
		const token = localStorage.getItem('access_token');
		if (!token) {
			goto('/login', { replaceState: true });
			return;
		}

		apiClient.setAuthToken(token);

		try {
			const response = await apiClient.get('/auth/me');
			currentUser = response;
			loading = false;
		} catch (error) {
			console.error('Authentication error:', error);
			localStorage.removeItem('access_token');
			apiClient.setAuthToken(null);
			goto('/login', { replaceState: true });
		}
	});

	function handleLogout() {
		localStorage.removeItem('access_token');
		apiClient.setAuthToken(null);
		currentUser = null;
		notificationMessage = 'You have been successfully logged out.';
		setTimeout(() => {
			notificationMessage = null;
			goto('/login', { replaceState: true });
		}, 1500);
	}

	function toggleAdminPanel() {
		showAdminPanel = !showAdminPanel;
		if (showAdminPanel) {
			checkMongoStatus();
		}
	}

	async function checkMongoStatus() {
		try {
			mongoStatus = 'checking';
			// Try to get user info to check if backend/MongoDB is working
			await apiClient.get('/auth/me');
			mongoStatus = 'connected';
		} catch (error) {
			console.error('MongoDB status check failed:', error);
			mongoStatus = 'error';
		}
	}

	function openMinioConsole() {
		window.open('http://localhost:9001', '_blank');
	}

	function openAPIDocumentation() {
		window.open('http://localhost:8000/docs', '_blank');
	}


</script>

<svelte:head>
	<title>Cloud Drive - Professional File Manager</title>
</svelte:head>

{#if loading}
	<LoadingSpinner />
{:else if currentUser}
	<!-- Ultra Professional Technical Navigation Bar -->
	<nav class="bg-slate-900 border-b border-slate-700 shadow-2xl">
		<div class="max-w-full mx-auto px-8">
			<div class="flex items-center justify-between h-20">
				<!-- Left: Brand Identity -->
				<div class="flex items-center space-x-4">
					<div class="w-11 h-11 bg-gradient-to-br from-blue-600 to-blue-700 rounded-xl flex items-center justify-center shadow-lg">
						<svg class="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2-2z"></path>
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5a2 2 0 012-2h4a2 2 0 012 2v2H8V5z"></path>
						</svg>
					</div>
					<div>
						<h1 class="text-xl font-bold text-white tracking-tight">Cloud Drive</h1>
						<p class="text-sm text-slate-300 font-medium">Enterprise File System</p>
					</div>
				</div>

				<!-- Right: Control Panel -->
				<div class="flex items-center space-x-3">
					<!-- Admin Panel Button -->
					{#if dev}
					<button
						on:click={toggleAdminPanel}
						class="flex items-center gap-2.5 px-4 py-2.5 bg-slate-700/80 hover:bg-slate-600/80 text-slate-200 hover:text-white rounded-lg shadow-md hover:shadow-lg transition-all duration-200 border border-slate-600/50"
					>
						<div class="p-1 bg-slate-600/60 rounded-md">
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path>
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>
							</svg>
						</div>
						<span class="font-medium text-sm">Admin Panel</span>
					</button>
					{/if}

					<!-- User Profile Button -->
					<button class="flex items-center gap-2.5 px-4 py-2.5 bg-slate-700/80 hover:bg-slate-600/80 text-slate-200 hover:text-white rounded-lg shadow-md hover:shadow-lg transition-all duration-200 border border-slate-600/50">
						<div class="p-1 bg-slate-600/60 rounded-md">
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
							</svg>
						</div>
						<div class="text-left">
							<p class="text-sm font-medium">{currentUser?.username || currentUser?.email || 'User'}</p>
						</div>
					</button>

					<!-- Logout Button -->
					<button
						on:click={handleLogout}
						class="flex items-center gap-2.5 px-4 py-2.5 bg-slate-700/80 hover:bg-slate-600/80 text-slate-200 hover:text-white rounded-lg shadow-md hover:shadow-lg transition-all duration-200 border border-slate-600/50"
					>
						<div class="p-1 bg-slate-600/60 rounded-md">
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"></path>
							</svg>
						</div>
						<span class="font-medium text-sm">Exit</span>
					</button>
				</div>
			</div>
		</div>
	</nav>

	<!-- Admin Panel Modal -->
	{#if showAdminPanel}
		<div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4 backdrop-blur-sm">
			<div class="bg-white rounded-2xl shadow-2xl max-w-md w-full border border-gray-200 overflow-hidden">
				<!-- Header -->
				<div class="bg-gradient-to-r from-slate-800 to-slate-700 px-6 py-4">
					<div class="flex items-center justify-between">
						<div class="flex items-center gap-3">
							<div class="w-8 h-8 bg-orange-500 rounded-lg flex items-center justify-center">
								<svg class="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path>
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>
								</svg>
							</div>
							<div>
								<h3 class="text-lg font-semibold text-white">Admin Panel</h3>
								<p class="text-xs text-gray-300">System Tools & Status</p>
							</div>
						</div>
						<button
							on:click={toggleAdminPanel}
							class="text-gray-400 hover:text-white transition-colors duration-200"
						>
							<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
							</svg>
						</button>
					</div>
				</div>

				<!-- Content -->
				<div class="p-6 space-y-4">
					<!-- System Status -->
					<div class="bg-gray-50 rounded-xl p-4 border border-gray-200">
						<h4 class="text-sm font-semibold text-gray-800 mb-3 flex items-center gap-2">
							<svg class="w-4 h-4 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
							</svg>
							System Status
						</h4>
						<div class="flex items-center justify-between py-2">
							<span class="text-sm text-gray-600">MongoDB Connection</span>
							<div class="flex items-center gap-2">
								{#if mongoStatus === 'checking'}
									<div class="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
									<span class="text-xs text-blue-600">Checking...</span>
								{:else if mongoStatus === 'connected'}
									<div class="w-3 h-3 bg-green-500 rounded-full"></div>
									<span class="text-xs text-green-600 font-medium">✅ Connected</span>
								{:else}
									<div class="w-3 h-3 bg-red-500 rounded-full"></div>
									<span class="text-xs text-red-600 font-medium">❌ Error</span>
								{/if}
							</div>
						</div>
					</div>

					<!-- Quick Access Links -->
					<div class="space-y-3">
						<h4 class="text-sm font-semibold text-gray-800 flex items-center gap-2">
							<svg class="w-4 h-4 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"></path>
							</svg>
							Quick Access
						</h4>
						
						<!-- MinIO Console -->
						<button
							on:click={openMinioConsole}
							class="w-full flex items-center justify-between p-3 bg-blue-50 hover:bg-blue-100 border border-blue-200 rounded-lg transition-colors duration-200 group"
						>
							<div class="flex items-center gap-3">
								<div class="w-8 h-8 bg-blue-500 rounded-lg flex items-center justify-center">
									<svg class="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4"></path>
									</svg>
								</div>
								<div class="text-left">
									<p class="text-sm font-medium text-blue-800">MinIO Console</p>
									<p class="text-xs text-blue-600">localhost:9001</p>
								</div>
							</div>
							<svg class="w-4 h-4 text-blue-500 group-hover:translate-x-1 transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"></path>
							</svg>
						</button>

						<!-- API Documentation -->
						<button
							on:click={openAPIDocumentation}
							class="w-full flex items-center justify-between p-3 bg-green-50 hover:bg-green-100 border border-green-200 rounded-lg transition-colors duration-200 group"
						>
							<div class="flex items-center gap-3">
								<div class="w-8 h-8 bg-green-500 rounded-lg flex items-center justify-center">
									<svg class="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
									</svg>
								</div>
								<div class="text-left">
									<p class="text-sm font-medium text-green-800">API Documentation</p>
									<p class="text-xs text-green-600">FastAPI Swagger Docs</p>
								</div>
							</div>
							<svg class="w-4 h-4 text-green-500 group-hover:translate-x-1 transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"></path>
							</svg>
						</button>
					</div>

					<!-- Environment Info -->
					<!-- Removed demo text as requested -->
				</div>
			</div>
		</div>
	{/if}

	<FileManager />
{/if}

{#if notificationMessage}
	<Notification message={notificationMessage} type="success" />
{/if}

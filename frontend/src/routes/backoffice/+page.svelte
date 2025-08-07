<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { apiClient } from '$lib/api';
	import LoadingSpinner from '$lib/components/LoadingSpinner.svelte';

	let currentUser: any = null;
	let loading = true;

	onMount(async () => {
		const token = localStorage.getItem('access_token');
		if (!token) {
			goto('/login', { replaceState: true });
			return;
		}

		apiClient.setAuthToken(token);

		try {
			// Verify authentication
			const userResponse = await apiClient.get('/auth/me');
			currentUser = userResponse;
			loading = false;
		} catch (err: any) {
			console.error('Authentication error:', err);
			localStorage.removeItem('access_token');
			apiClient.setAuthToken(null);
			goto('/login', { replaceState: true });
		}
	});

	function handleLogout() {
		localStorage.removeItem('access_token');
		apiClient.setAuthToken(null);
		currentUser = null;
		goto('/login', { replaceState: true });
	}
</script>

<svelte:head>
	<title>Backoffice - File Manager</title>
</svelte:head>

{#if loading}
	<div class="flex justify-center items-center min-h-screen">
		<LoadingSpinner />
	</div>
{:else if currentUser}
	<div class="min-h-screen bg-gray-100">
		<!-- Header -->
		<div class="bg-white shadow-sm border-b">
			<div class="max-w-7xl mx-auto px-2 sm:px-4 lg:px-8">
				<div class="flex flex-col sm:flex-row justify-between items-start sm:items-center py-3 sm:py-4 space-y-2 sm:space-y-0">
					<div class="flex flex-col sm:flex-row items-start sm:items-center space-y-2 sm:space-y-0 sm:space-x-4">
						<h1 class="text-lg sm:text-xl lg:text-2xl font-bold text-gray-900">Backoffice</h1>
						<nav class="flex flex-wrap space-x-2 sm:space-x-4">
							<a href="/dashboard" class="text-blue-600 hover:text-blue-800 font-medium text-sm sm:text-base">
								← Back to Dashboard
							</a>
						</nav>
					</div>
					<div class="flex flex-col sm:flex-row items-start sm:items-center space-y-2 sm:space-y-0 sm:space-x-4 w-full sm:w-auto">
						<span class="text-xs sm:text-sm text-gray-600">Welcome, <strong>{currentUser.username}</strong></span>
						<button
							on:click={handleLogout}
							class="bg-red-500 hover:bg-red-600 text-white font-medium py-1.5 px-3 sm:py-2 sm:px-4 rounded-md transition-colors text-sm sm:text-base w-full sm:w-auto"
						>
							🚪 Logout
						</button>
					</div>
				</div>
			</div>
		</div>

		<!-- Main Content -->
		<div class="max-w-7xl mx-auto px-2 sm:px-4 lg:px-8 py-4 sm:py-8">
			<div class="bg-white rounded-lg shadow-sm border p-6 sm:p-8 text-center">
				<div class="text-6xl mb-4">🏢</div>
				<h2 class="text-2xl font-bold text-gray-900 mb-4">Backoffice Area</h2>
				<p class="text-gray-600 mb-6">This section has been simplified.</p>
				<a href="/dashboard" class="inline-block bg-blue-500 hover:bg-blue-600 text-white font-medium py-3 px-6 rounded-lg transition-colors">
					Return to File Manager
				</a>
			</div>
		</div>
	</div>
{/if}

<script lang="ts">
	import Login from '$lib/components/Login.svelte';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { apiClient } from '$lib/api';
	import LoadingSpinner from '$lib/components/LoadingSpinner.svelte';
	import { browser } from '$app/environment';

	let checkingAuth = false;

	onMount(async () => {
		if (!browser) {
			return;
		}

		// Check if user is already authenticated
		try {
			const token = localStorage.getItem('access_token');
			
			if (token) {
				checkingAuth = true;
				apiClient.setAuthToken(token);
				
				const timeoutPromise = new Promise((_, reject) => 
					setTimeout(() => reject(new Error('Timeout')), 5000)
				);
				
				try {
					const response = await Promise.race([
						apiClient.get('/auth/me'),
						timeoutPromise
					]);
					
					goto('/dashboard', { replaceState: true });
					return;
				} catch (error) {
					apiClient.setAuthToken(null);
					localStorage.removeItem('access_token');
				}
			}
		} catch (error) {
			console.error('Auth check error:', error);
		} finally {
			checkingAuth = false;
		}
	});

	function handleLoginSuccess() {
		goto('/dashboard', { replaceState: true });
	}
</script>

<svelte:head>
	<title>Login - File Manager</title>
</svelte:head>

<main class="min-h-screen bg-gray-50 flex items-center justify-center">
	<div class="w-full max-w-lg mx-auto p-6">
		<Login on:login-success={handleLoginSuccess} />
	</div>
</main>
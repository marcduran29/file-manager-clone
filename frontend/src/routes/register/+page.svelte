<script lang="ts">
	import Register from '$lib/components/Register.svelte';
	import { goto } from '$app/navigation';

	function goToLogin() {
		goto('/login');
	}
</script>

<svelte:head>
	<title>Register - File Manager</title>
</svelte:head>

<main class="min-h-screen bg-gray-50 flex items-center justify-center">
	<div class="w-full max-w-lg mx-auto p-6">
		<Register 
			on:switch-to-login={goToLogin}
			isFirstUser={false}
		/>
	</div>
</main>

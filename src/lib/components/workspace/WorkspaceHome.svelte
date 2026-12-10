<script lang="ts">
	import type { WorkspaceContext } from '$lib/types';
	import { getPageContext } from '$lib/utils/page';
	import { config, user, WEBUI_NAME, type WorkspaceSection } from '$lib/stores';
	import { formatNumber } from '$lib/utils';
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import PageTitle from '$lib/components/common/PageTitle.svelte';

	const { goto } = getPageContext();
	const i18n = getContext<Writable<i18nType>>('i18n');
	const { workspaceCounts } = getContext<WorkspaceContext>('workspace');

	type HomeSection = {
		id: WorkspaceSection;
		href: string;
		label: string;
		visible: boolean;
	};

	$: isAdmin = $user?.role === 'admin';
	$: sections = (
		[
			{
				id: 'models',
				href: '/workspace/models',
				label: $i18n.t('Models'),
				visible: isAdmin || !!$user?.permissions?.workspace?.models
			},
			{
				id: 'knowledge',
				href: '/workspace/knowledge',
				label: $i18n.t('Knowledge'),
				visible: isAdmin || !!$user?.permissions?.workspace?.knowledge
			},
			{
				id: 'prompts',
				href: '/workspace/prompts',
				label: $i18n.t('Prompts'),
				visible: isAdmin || !!$user?.permissions?.workspace?.prompts
			},
			{
				id: 'skills',
				href: '/workspace/skills',
				label: $i18n.t('Skills'),
				visible: isAdmin || !!$user?.permissions?.workspace?.skills
			},
			{
				id: 'tools',
				href: '/workspace/tools',
				label: $i18n.t('Tools'),
				visible:
					!!$config?.features?.enable_tools &&
					(isAdmin || !!$user?.permissions?.workspace?.tools)
			}
		] satisfies HomeSection[]
	).filter((section) => section.visible);

	onMount(() => {
		if (!sections.length) {
			goto('/', { replaceState: true });
		}
	});
</script>

<PageTitle title={$i18n.t('Workspace') + ' / ' + $WEBUI_NAME} />

{#if sections.length}
	<div class="flex flex-col divide-y divide-base-200/80 dark:divide-base-800/80">
		{#each sections as section (section.id)}
			<a
				href={section.href}
				class="-mx-2 flex min-h-7 items-center justify-between gap-2.5 rounded-lg px-2 py-2.5 text-xs transition-colors hover:bg-base-1000/[0.04] focus-visible:bg-base-1000/[0.04] dark:hover:bg-base-0/[0.06] dark:focus-visible:bg-base-0/[0.06]"
			>
				<span class="min-w-0 text-base-800 dark:text-base-200">{section.label}</span>
				<span class="shrink-0 text-base-500 dark:text-base-400">
					{formatNumber($workspaceCounts[section.id] ?? 0)}
				</span>
			</a>
		{/each}
	</div>
{/if}

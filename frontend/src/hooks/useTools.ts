import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toolsApi, ToolCreate } from '../services/api'

export function useTools() {
  return useQuery({
    queryKey: ['tools'],
    queryFn: toolsApi.list,
  })
}

export function useTool(id: string) {
  return useQuery({
    queryKey: ['tools', id],
    queryFn: () => toolsApi.get(id),
    enabled: !!id,
  })
}

export function useCreateTool() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: ToolCreate) => toolsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tools'] })
    },
  })
}

export function useUpdateTool() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ToolCreate> }) =>
      toolsApi.update(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ['tools'] })
      queryClient.invalidateQueries({ queryKey: ['tools', id] })
    },
  })
}

export function useDeleteTool() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => toolsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tools'] })
    },
  })
}

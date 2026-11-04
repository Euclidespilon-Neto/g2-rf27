import type { OrgNode } from "../api/people";

export interface TreeNode {
  person: OrgNode;
  children: TreeNode[];
}

const byName = (a: TreeNode, b: TreeNode) => a.person.full_name.localeCompare(b.person.full_name, "pt-BR");

/** Monta a árvore pelo supervisor. Quem não tem supervisor na lista fica na raiz. */
export function buildTree(people: OrgNode[]): TreeNode[] {
  const nodes = new Map(people.map((person) => [person.id, { person, children: [] as TreeNode[] }]));
  const roots: TreeNode[] = [];
  for (const node of nodes.values()) {
    const parent = node.person.manager_id ? nodes.get(node.person.manager_id) : undefined;
    if (parent) parent.children.push(node);
    else roots.push(node);
  }
  for (const node of nodes.values()) node.children.sort(byName);
  return roots.sort(byName);
}

/** Quem está abaixo da pessoa, em qualquer nível. Não pode virar supervisor dela. */
export function descendantsOf(people: OrgNode[], id: string): Set<string> {
  const found = new Set<string>();
  const pending = [id];
  while (pending.length) {
    const current = pending.pop();
    for (const person of people) {
      if (person.manager_id === current && !found.has(person.id)) {
        found.add(person.id);
        pending.push(person.id);
      }
    }
  }
  return found;
}

export function countDescendants(node: TreeNode): number {
  return node.children.reduce((total, child) => total + 1 + countDescendants(child), 0);
}

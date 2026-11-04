import { describe, expect, it } from "vitest";
import type { OrgNode } from "../api/people";
import { buildTree, countDescendants, descendantsOf } from "./orgTree";

const person = (id: string, manager_id: string | null = null): OrgNode => ({
  id, full_name: id, email: `${id}@x.com`, position: null, area_id: null, area_name: null, manager_id,
});

const people = [person("Dev", "Gestora"), person("Ceo"), person("Gestora", "Ceo"), person("Ana", "Gestora"), person("Orfão", "inativo")];

describe("orgTree", () => {
  it("monta a árvore pelo supervisor, com raízes e filhos em ordem alfabética", () => {
    const roots = buildTree(people);

    expect(roots.map((node) => node.person.id)).toEqual(["Ceo", "Orfão"]);
    expect(roots[0].children[0].children.map((node) => node.person.id)).toEqual(["Ana", "Dev"]);
    expect(countDescendants(roots[0])).toBe(3);
  });

  it("lista todos abaixo da pessoa", () => {
    expect([...descendantsOf(people, "Ceo")].sort()).toEqual(["Ana", "Dev", "Gestora"]);
    expect(descendantsOf(people, "Dev").size).toBe(0);
  });
});

"""Schema inference and structural definitions for Valispect."""

from typing import Any, Dict, List, Optional, Tuple, Type, Union, Set


class Field:
    """Represents expected type and constraints for a schema node."""

    def __init__(
        self,
        expected_type: Union[Type[Any], Tuple[Type[Any], ...], List[Type[Any]]],
        required: bool = True,
        nullable: bool = False,
        nested_schema: Optional["Schema"] = None,
        item_schema: Optional["Field"] = None,
    ) -> None:
        if isinstance(expected_type, list):
            self.expected_type: Union[Type[Any], Tuple[Type[Any], ...]] = tuple(expected_type)
        else:
            self.expected_type = expected_type
        self.required = required
        self.nullable = nullable
        self.nested_schema = nested_schema
        self.item_schema = item_schema

    def to_dict(self) -> Dict[str, Any]:
        if isinstance(self.expected_type, tuple):
            types_str = [t.__name__ for t in self.expected_type]
        else:
            types_str = self.expected_type.__name__
        res: Dict[str, Any] = {
            "type": types_str,
            "required": self.required,
            "nullable": self.nullable,
        }
        if self.nested_schema:
            res["fields"] = self.nested_schema.to_dict()
        if self.item_schema:
            res["item"] = self.item_schema.to_dict()
        return res


class Schema:
    """Defines a data structure contract composed of named fields."""

    def __init__(self, fields: Optional[Dict[str, Field]] = None) -> None:
        self.fields: Dict[str, Field] = fields if fields is not None else {}

    def add_field(self, name: str, field: Field) -> None:
        self.fields[name] = field

    @classmethod
    def infer(cls, data: Any) -> "Schema":
        """Infers a Schema definition from a reference Python object (dict)."""
        if not isinstance(data, dict):
            raise TypeError("Schema.infer expects a dictionary object.")

        fields: Dict[str, Field] = {}
        for key, val in data.items():
            key_str = str(key) if not isinstance(key, str) else key
            fields[key_str] = cls._infer_field(val)

        return cls(fields)

    @classmethod
    def _infer_field(cls, value: Any) -> Field:
        if value is None:
            return Field(expected_type=object, nullable=True)

        val_type = type(value)
        if val_type is dict:
            return Field(
                expected_type=dict,
                nested_schema=cls.infer(value),
            )
        elif val_type in (list, set, tuple):
            item_field = None
            if len(value) > 0:
                item_types: Set[Type[Any]] = {type(elem) for elem in value if elem is not None}
                if item_types:
                    item_tuple = tuple(item_types)
                    target_type: Union[Type[Any], Tuple[Type[Any], ...]] = (
                        item_tuple[0] if len(item_tuple) == 1 else item_tuple
                    )
                    item_field = Field(expected_type=target_type)
            return Field(
                expected_type=val_type,
                item_schema=item_field,
            )
        else:
            return Field(expected_type=val_type)

    def to_dict(self) -> Dict[str, Any]:
        return {k: v.to_dict() for k, v in self.fields.items()}

import pytest

from codeguardian.models.common import Language
from codeguardian.models.repository import SourceFile
from codeguardian.parsers.java_extractor import JavaExtractor


@pytest.fixture
def extractor():
    return JavaExtractor()


@pytest.fixture
def source_file():
    return SourceFile(
        id="file-001",
        repository_id="repo-001",
        relative_path="OwnerService.java",
        language=Language.JAVA,
    )


def test_extract_package_and_imports(extractor, source_file):
    source = b"""
    package com.example;
    import java.util.List;

    public class OwnerService {}
    """

    result = extractor.extract(source_file, source)

    assert result.package_name == "com.example"
    assert len(result.imports) == 1
    assert result.imports[0].module == "java.util.List"


def test_extract_class(extractor, source_file):
    source = b"""
    package com.example;

    public class OwnerService {}
    """

    result = extractor.extract(source_file, source)

    assert len(result.classes) == 1

    owner_class = result.classes[0]
    assert owner_class.name == "OwnerService"
    assert owner_class.kind.value == "class"
    assert owner_class.access_modifier.value == "public"


def test_extract_attribute(extractor, source_file):
    source = b"""
    public class OwnerService {
        private String name;
    }
    """

    result = extractor.extract(source_file, source)

    attribute = result.classes[0].attributes[0]

    assert attribute.name == "name"
    assert attribute.type_annotation == "String"
    assert attribute.access_modifier.value == "private"


def test_extract_method_and_parameter(extractor, source_file):
    source = b"""
    public class OwnerService {
        public Owner findOwner(Long id) {
            return null;
        }
    }
    """

    result = extractor.extract(source_file, source)

    method = result.classes[0].methods[0]

    assert method.name == "findOwner"
    assert method.return_type == "Owner"
    assert len(method.parameters) == 1
    assert method.parameters[0].name == "id"
    assert method.parameters[0].type_annotation == "Long"
    assert method.access_modifier.value == "public"


def test_extract_constructor(extractor, source_file):
    source = b"""
    public class OwnerService {
        public OwnerService(String name) {}
    }
    """

    result = extractor.extract(source_file, source)

    constructor = result.classes[0].methods[0]

    assert constructor.name == "OwnerService"
    assert constructor.kind.value == "constructor"
    assert len(constructor.parameters) == 1
    assert constructor.parameters[0].name == "name"


def test_extract_multiple_classes(extractor, source_file):
    source = b"""
    class Owner {}
    class OwnerService {}
    """

    result = extractor.extract(source_file, source)

    assert len(result.classes) == 2
    assert [cls.name for cls in result.classes] == [
        "Owner",
        "OwnerService",
    ]


def test_extract_parse_errors(extractor, source_file):
    source = b"""
    public class OwnerService {
        public void broken( {
    }
    """

    result = extractor.extract(source_file, source)

    assert result.parse_errors